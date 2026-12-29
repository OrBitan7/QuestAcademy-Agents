"""Logistics specialist: candidate enumeration + optional local LLM preference selection."""
from itertools import product
from world import dates, weekday, empty_days, travelers, time_bounds
from model import propose

PROMPT = """You are the logistics specialist. Choose one candidate_index from the supplied candidates.
All entries have already been checked for mandatory constraints. Prefer a quiet hotel for Noa,
reasonable prices and more usable trip time. Never add a candidate or change its fields.
Return ONLY JSON: {"candidate_index": 0, "reason": "short English rationale"}."""

def partitions(ids):
    if not ids:
        yield []
        return
    first, rest = ids[0], ids[1:]
    for p in partitions(rest):
        yield [[first]]+p
    for j, partner in enumerate(rest):
        for p in partitions(rest[:j]+rest[j+1:]):
            yield [[first,partner]]+p

class LogisticsAgent:
    name = "logistics"
    def __init__(self,w,enabled=True):
        self.w,self.enabled=w,enabled

    def enumerate(self,s,ids=None):
        w=self.w
        ids=list(ids or travelers(s))
        ds=dates(s)
        start,end=ds[0].isoformat(),ds[-1].isoformat()
        tm=travelers(s)
        for city in s["destinations_allowed"]:
            outbound=[t for t in w.transport.values() if t["city"]==city and t["direction"]=="outbound" and weekday(ds[0]) in t["days"]]
            returns=[t for t in w.transport.values() if t["city"]==city and t["direction"]=="return" and weekday(ds[-1]) in t["days"]]
            for h in w.hotels.values():
                if h["city"]!=city: continue
                # All legal single/double partitions, allowing the personal cap to determine room sharing.
                room_options=[]
                for r in partitions(ids):
                    rooms=[{"room_type":"single" if len(x)==1 else "double","traveler_ids":x} for x in r]
                    prices=h["room_price_per_night"]
                    personal={i: prices[x["room_type"]]*(len(ds)-1)/len(x["traveler_ids"]) for x in rooms for i in x["traveler_ids"]}
                    total=sum(prices[x["room_type"]]*(len(ds)-1) for x in rooms)
                    cap_cost=sum(personal[i] for i in ids if tm[i]["personal_budget_ils"] is not None)
                    room_options.append((total,cap_cost,rooms))
                # Keep every distinct room-cost/capped-person-cost pair; dominated arrangements are irrelevant.
                best={}
                for total,cap_cost,rooms in room_options:
                    coords=(total,tuple(prices[x["room_type"]]/len(x["traveler_ids"]) for i in ids if tm[i]["personal_budget_ils"] is not None for x in rooms if i in x["traveler_ids"]))
                    best.setdefault(coords,rooms)
                for out,ret,rooms in product(outbound,returns,best.values()):
                    yield {"scenario_id":s["scenario_id"],"status":"feasible","destination":city,"traveler_ids":ids,
                           "transport":[{"transport_id":t["id"],"date":d,"traveler_ids":ids} for t,d in [(out,start),(ret,end)]],
                           "lodging":[{"hotel_id":h["id"],"check_in":start,"check_out":end,"rooms":rooms}],
                           "days":empty_days(s),"documents":[{"doc_id":d,"traveler_ids":ids} for d in w.rules["destinations"][city]["documents"]],
                           "tradeoffs":[]}

    def select(self,s,candidates):
        # Each tuple is (base plan, exact budget report). Choose among safe alternatives.
        def key(p):
            plan,b=p
            h=self.w.hotels[plan["lodging"][0]["hotel_id"]]
            bounds=time_bounds(self.w,s,plan)
            usable=sum(max(0,e-a) for a,e in bounds.values())
            # Quiet is a soft wish; time and cost are secondary tie-breakers.
            return (not h["quiet"] if "noa" in plan["traveler_ids"] else False, b["total"]-usable*0.35,b["total"],plan["destination"])
        ordered=sorted(candidates,key=key)
        # Diversify: one candidate per unique destination / hotel / transport pair.
        choices=[]; seen=set()
        for p,b in ordered:
            k=(p["destination"],p["lodging"][0]["hotel_id"],tuple(t["transport_id"] for t in p["transport"]))
            if k not in seen:
                seen.add(k); choices.append((p,b))
            if len(choices)==5:break
        payload={"candidates":[{"candidate_index":i,"destination":p["destination"],"hotel_id":p["lodging"][0]["hotel_id"],
                                "quiet":self.w.hotels[p["lodging"][0]["hotel_id"]]["quiet"],
                                "transport":[t["transport_id"] for t in p["transport"]],
                                "base_cost":b["total"],"remaining_group":b["remaining_group"],
                                "usable_minutes":sum(max(0,e-a) for a,e in time_bounds(self.w,s,p).values())}
                               for i,(p,b) in enumerate(choices)]}
        result=propose(PROMPT,payload,enabled=self.enabled)
        response=result["response"]
        idx=response.get("candidate_index") if isinstance(response,dict) else None
        if type(idx) is not int or not 0<=idx<len(choices):
            idx=0
            result["selection_fallback"]=True
        # Do not let a model silently violate the quiet wish if an accessible quiet option exists.
        if payload["candidates"][0]["quiet"] and not payload["candidates"][idx]["quiet"]:
            idx=0
            result["selection_fallback"]=True
        return choices[idx], {"payload":payload,"model":result,"selected_index":idx}
