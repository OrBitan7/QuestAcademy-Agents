"""Constraint specialist. Independent non-financial checks; no authority to waive rules."""
from collections import Counter, defaultdict
from datetime import date
from world import dates, weekday, minutes, hours, travelers, add_months

class ConstraintAgent:
    name = "constraints"
    def __init__(self,w):
        self.w=w

    def evaluate(self,s,p,relax=()):
        w=self.w; errors=[]; tm=travelers(s); ds=dates(s); start,end=ds[0],ds[-1]
        ids=p.get("traveler_ids",list(tm)); active=set(ids)
        def err(code,msg): errors.append(f"{code}: {msg}")
        if not ids or len(ids)!=len(active) or not active<=set(tm):
            err("travelers","unknown, empty or duplicate travelers")
            return {"approved":False,"violations":errors}
        if active!=set(tm) and "everyone_travels" not in relax:err("everyone_travels","not all travelers included")
        if p.get("scenario_id")!=s["scenario_id"]:err("schema","scenario_id mismatch")
        city=p.get("destination")
        if city not in s["destinations_allowed"] or city not in w.rules["destinations"]:
            return {"approved":False,"violations":["grounding: unknown/disallowed destination"]}
        rule=w.rules["destinations"][city]
        if s["abroad_only"] and not rule["abroad"] and "abroad_only" not in relax:err("abroad_only","destination is domestic")
        pr=rule["passport"]
        if pr and "passport" not in relax:
            required=add_months(end,pr["min_validity_months_after_departure"]) if pr["type"]=="schengen" else end
            for i in ids:
                if date.fromisoformat(tm[i]["passport_expires"])<required:
                    err("passport",f"{i} expires {tm[i]['passport_expires']}; {city} requires {required}")
        def who(item):
            group=item.get("traveler_ids",[])
            if not group or len(group)!=len(set(group)) or not set(group)<=active:err("travelers","empty, duplicate or unknown participant")
            return [i for i in group if i in active]
        def access(item, people):
            for i in people:
                cap=tm[i]["max_steps"]
                if cap is not None and item["steps"]>cap:err("steps",f"{i}: {item['id']} has {item['steps']} steps (max {cap})")
        doc_count=Counter()
        for d in p.get("documents",[]):
            if d.get("doc_id") not in rule["documents"]:err("documents","unrequired/unknown document "+str(d.get("doc_id")))
            for i in who(d):doc_count[d.get("doc_id"),i]+=1
        for d in rule["documents"]:
            for i in ids:
                if doc_count[d,i]!=1:err("documents",f"{i} must have exactly one {d}")
        tickets=Counter(); arrive={}; leave={}
        for item in p.get("transport",[]):
            t=w.transport.get(item.get("transport_id"))
            if not t or t["city"]!=city:
                err("grounding","unknown or wrong-city transport "+str(item.get("transport_id")));continue
            d=date.fromisoformat(item["date"])
            expected=start if t["direction"]=="outbound" else end
            if d!=expected or weekday(d) not in t["days"]:err("transport",f"{t['id']} unavailable on {d}")
            for i in who(item):
                tickets[i,t["direction"]]+=1
                if t["direction"]=="outbound":arrive[i]=minutes(t["arrive"])+rule["transfer_min"]
                else:
                    buf=w.rules["timing"]["flight_checkin_buffer_min" if t["mode"]=="flight" else "bus_buffer_min"]
                    leave[i]=minutes(t["depart"])-buf-rule["transfer_min"]
        for i in ids:
            for direction in ("outbound","return"):
                if tickets[i,direction]!=1:err("transport",f"{i} requires one {direction}")
        beds=Counter()
        for l in p.get("lodging",[]):
            h=w.hotels.get(l.get("hotel_id"))
            if not h or h["city"]!=city:err("grounding","unknown or wrong-city hotel "+str(l.get("hotel_id")));continue
            ci,co=date.fromisoformat(l["check_in"]),date.fromisoformat(l["check_out"])
            if not start<=ci<co<=end:err("lodging","invalid check-in/check-out")
            for r in l["rooms"]:
                group=who(r); rt=r["room_type"]
                if rt not in w.rules["room_types"] or len(group)>w.rules["room_types"].get(rt,0):err("lodging","invalid room capacity")
                access(h,group)
                for i in group:
                    for d in ds[:-1]:
                        if ci<=d<co:beds[i,d]+=1
        for i in ids:
            for d in ds[:-1]:
                if beds[i,d]!=1:err("lodging",f"{i} has {beds[i,d]} beds on {d}")
        day_counts=Counter()
        busy=defaultdict(list)
        for day in p.get("days",[]):
            d=date.fromisoformat(day["date"]);day_counts[d]+=1
            if d not in ds:err("days","date outside trip")
            for item in day.get("items",[]):
                a=w.activities.get(item.get("activity_id"))
                if not a or a["city"]!=city:err("grounding","unknown or wrong-city activity "+str(item.get("activity_id")));continue
                group=who(item);access(a,group)
                if weekday(d) not in a["days"]:err("activity",f"{a['id']} closed on {weekday(d)}")
                st,en=minutes(item["start"]),minutes(item["end"]);o,c=hours(a,d)
                if st<o or en>c or en-st<a["duration_min"]:err("activity",f"{a['id']} hours/duration invalid on {d}")
                if "יציאה אחת ביום" in a.get("notes","") and st!=o:err("activity",f"{a['id']} fixed departure at opening")
                for i in group:
                    if tm[i]["dietary"]=="vegetarian" and a["category"]=="food" and a["vegetarian_ok"] is not True:err("dietary",f"{i}: {a['id']} is not vegetarian friendly")
                    if d==start and st<arrive.get(i,1440):err("timing",f"{i}: activity starts before arrival/transfer")
                    if d==end and en>leave.get(i,0):err("timing",f"{i}: activity ends after return buffer")
                    if any(st<e and a_start<en for a_start,e in busy[i,d]):err("overlap",f"{i} on {d}")
                    busy[i,d].append((st,en))
        if set(day_counts)!=set(ds) or any(n!=1 for n in day_counts.values()):err("days","exactly one entry per trip date required")
        return {"approved":not errors,"violations":errors}
