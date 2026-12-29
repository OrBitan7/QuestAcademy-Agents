"""Itinerary specialist: model priorities and grounded, budget-aware scheduler."""
import copy
from world import dates, weekday, minutes, clock, hours, travelers, time_bounds
from model import propose

PROMPT = """You are the itinerary specialist. Prioritize which catalog activity IDs to schedule.
Favor shared accessible nature, relaxation and culture; vegetarian food for the whole group;
nightlife can be for Itai only so Noa can rest. Use only IDs in activities; do not invent times or costs.
Return only JSON: {"priority_ids":["existing activity id","..."],"reason":"brief rationale"}."""

class ItineraryAgent:
    name="itinerary"
    def __init__(self,w,enabled=True):
        self.w,self.enabled=w,enabled

    def plan(self,s,base,budget,feedback=None):
        w=self.w; p=copy.deepcopy(base);tm=travelers(s);ids=p["traveler_ids"];ds=dates(s)
        bounds=time_bounds(w,s,p); city=p["destination"]
        acts=[a for a in w.activities.values() if a["city"]==city]
        payload={"destination":city,"travelers":[{k:tm[i][k] for k in ["id","max_steps","dietary","wishes"]} for i in ids],
                 "remaining_group":budget["remaining_group"],"remaining_personal":budget["remaining_personal"],
                 "activities":[{k:a[k] for k in ["id","name","category","price_pp","duration_min","days","open","close","hours_override","steps","quiet","vegetarian_ok"]} for a in acts],
                 "feedback":feedback or []}
        decision=propose(PROMPT,payload,enabled=self.enabled)
        response=decision["response"]
        ranking=response.get("priority_ids",[]) if isinstance(response,dict) else []
        if not isinstance(ranking,list):ranking=[]
        ranking=[i for i in ranking if isinstance(i,str) and i in {a["id"] for a in acts}]
        rank={i:n for n,i in enumerate(ranking)}
        remaining=budget["remaining_group"]; individual=dict(budget["remaining_personal"])
        used=set()
        def affordable(a,group):
            return (remaining is None or a["price_pp"]*len(group)<=remaining) and all(individual[i] is None or a["price_pp"]<=individual[i] for i in group)
        def suitable(a,group):
            return all((tm[i]["max_steps"] is None or a["steps"]<=tm[i]["max_steps"]) and
                       not (tm[i]["dietary"]=="vegetarian" and a["category"]=="food" and a["vegetarian_ok"] is not True) for i in group)
        def schedule(a,d,group,earliest=None):
            nonlocal remaining
            if weekday(d) not in a["days"] or not suitable(a,group) or not affordable(a,group):return False
            day=p["days"][ds.index(d)]
            lo,hi=bounds[d];opening,closing=hours(a,d)
            earliest=max(lo,opening,earliest or 0)
            latest=min(hi,closing)-a["duration_min"]
            # Fixed departure notes are data, not model guesses.
            if "יציאה אחת ביום" in a.get("notes",""):
                slots=[opening] if opening>=earliest else []
            else:
                slots=range(((earliest+14)//15)*15,latest+1,15)
            for st in slots:
                en=st+a["duration_min"]
                if st>latest:continue
                if any(set(group)&set(x["traveler_ids"]) and
                       st<minutes(x["end"])+30 and minutes(x["start"])-30<en for x in day["items"]):continue
                day["items"].append({"activity_id":a["id"],"start":clock(st),"end":clock(en),"traveler_ids":list(group)})
                day["items"].sort(key=lambda x:x["start"])
                if remaining is not None:remaining-=a["price_pp"]*len(group)
                for i in group:
                    if individual[i] is not None:individual[i]-=a["price_pp"]
                used.add(a["id"]);return True
            return False
        def ranked(pool, preferred=None):
            return sorted(pool,key=lambda a:(a["id"] in used, a["category"]!=preferred if preferred else False,
                        not a["quiet"] if "noa" in ids else False,rank.get(a["id"],999),a["price_pp"],a["id"]))
        leisure=[a for a in acts if a["category"] in ("nature","relax","culture") and suitable(a,ids)]
        foods=[a for a in acts if a["category"]=="food" and suitable(a,ids)]
        # First reserve a nature event and optional nightlife before filling the itinerary.
        if "noa" in ids and "טבע" in tm["noa"]["wishes"]:
            for d in ds[1:-1]+ds[:1]+ds[-1:]:
                if any(schedule(a,d,ids) for a in ranked([a for a in leisure if a["category"]=="nature"],"nature")):break
        if "itai" in ids and "חיי לילה" in tm["itai"]["wishes"]:
            for d in ds[1:-1]+ds[:1]+ds[-1:]:
                if any(schedule(a,d,["itai"]) for a in ranked([a for a in acts if a["category"]=="nightlife"])):break
        # At least one shared non-food experience per usable day, then meals if available.
        for d in ds:
            day=p["days"][ds.index(d)]
            if not any(set(x["traveler_ids"])==set(ids) for x in day["items"]):
                any(schedule(a,d,ids) for a in ranked(leisure))
            any(schedule(a,d,ids,12*60) for a in ranked(foods))
        # One extra distinct daytime experience on full days if genuinely affordable and fits.
        for d in ds[1:-1]:
            for a in ranked([a for a in leisure if a["id"] not in used]):
                if schedule(a,d,ids):break
        # Human-readable tradeoffs from actual selections.
        hotel=w.hotels[p["lodging"][0]["hotel_id"]]
        scheduled=[(w.activities[x["activity_id"]],x) for day in p["days"] for x in day["items"]]
        trade=[]
        def note(i,issue,decision,reason):
            trade.append({"traveler_id":i,"issue":issue,"decision":decision,"reason":reason})
        if "noa" in ids and "שקט" in tm["noa"]["wishes"] and not hotel["quiet"]:
            note("noa","שקט","מלון שאינו מסומן כשקט",f"{hotel['id']} עומד באילוצים הקשיחים; השקט הוא העדפה ולא דרישה.")
        if "noa" in ids and not any(a["category"]=="nature" and "noa" in x["traveler_ids"] for a,x in scheduled):
            note("noa","טבע","לא שובצה פעילות טבע","לא נמצא מקום מתאים בחלונות הזמנים והתקציב שנותרו.")
        if "itai" in ids and any(a["category"]=="nightlife" and "itai" in x["traveler_ids"] for a,x in scheduled):
            note("noa" if "noa" in ids else "itai","שקט מול חיי לילה","בילוי ערב אופציונלי לאיתי בלבד","מאפשר לאיתי ליהנות מחיי לילה בלי לחייב את יתר הקבוצה.")
        elif "itai" in ids:
            note("itai","חיי לילה","לא שובץ בילוי לילה","אין חלון פתוח ומתאים בתקציב הזמין.")
        for day in p["days"]:
            if day["date"] in (ds[0].isoformat(),ds[-1].isoformat()) and not day["items"]:
                note(ids[0],"יום נסיעה",day["date"]+" ללא פעילות","חלון ההגעה/העזיבה וההעברה אינו מספיק לפעילות מתאימה.")
            if day["date"] in [d.isoformat() for d in ds[1:-1]] and not any(w.activities[x["activity_id"]]["category"]=="food" for x in day["items"]):
                note("itai" if "itai" in ids else ids[0],"ארוחה",day["date"]+" ללא פעילות מסעדה","לא נמצאה בחבילה מסעדה פתוחה ומתאימה שניתן לשבץ במסגרת הזמן והתקציב; אין להמציא ארוחה.")
        p["tradeoffs"]=trade
        return p,{"payload":payload,"model":decision,"remaining_group":remaining,"remaining_personal":individual}
