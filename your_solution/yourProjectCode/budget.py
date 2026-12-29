"""Budget specialist: deterministic accounting, caps, veto and remaining balance."""
from world import dates, travelers

class BudgetAgent:
    name = "budget"
    def __init__(self, world):
        self.w = world

    def limits(self, s):
        return {"group_cap":s["group_budget_ils"],"personal_caps":{i:t["personal_budget_ils"] for i,t in travelers(s).items()}}

    def evaluate(self, s, plan, relax=()):
        w = self.w
        ids = plan["traveler_ids"]
        personal = {i:0.0 for i in ids}
        categories = dict.fromkeys(("transport","lodging","activities","documents","local_transport"),0.0)
        def charge(cat, amount, who):
            if not who:
                raise ValueError("Empty participant allocation")
            categories[cat] += amount
            for i in who:
                personal[i] += amount/len(who)
        for t in plan["transport"]:
            charge("transport", w.transport[t["transport_id"]]["price_pp"]*len(t["traveler_ids"]), t["traveler_ids"])
        for l in plan["lodging"]:
            from datetime import date
            nights = (date.fromisoformat(l["check_out"])-date.fromisoformat(l["check_in"])).days
            for r in l["rooms"]:
                charge("lodging", w.hotels[l["hotel_id"]]["room_price_per_night"][r["room_type"]]*nights,r["traveler_ids"])
        for day in plan["days"]:
            for a in day["items"]:
                charge("activities",w.activities[a["activity_id"]]["price_pp"]*len(a["traveler_ids"]),a["traveler_ids"])
        for d in plan["documents"]:
            charge("documents", w.rules["documents"][d["doc_id"]]["fee_pp_ils"]*len(d["traveler_ids"]),d["traveler_ids"])
        local = w.rules["destinations"][plan["destination"]]["local_transport_pp_per_day"]*len(dates(s))
        charge("local_transport",local*len(ids),ids)
        caps = self.limits(s)
        total = sum(categories.values())
        errors = []
        if total > caps["group_cap"]:
            errors.append(f"budget: group {total:g} > {caps['group_cap']}")
        for i,c in personal.items():
            cap = caps["personal_caps"][i]
            if cap is not None and c > cap:
                errors.append(f"budget: {i} {c:g} > {cap}")
        return {"approved":not errors or "budget" in relax,"violations":errors,
                "total":round(total,2),"by_category":categories,"per_traveler":personal,
                "remaining_group":None if "budget" in relax else caps["group_cap"]-total,
                "remaining_personal":{i:None if "budget" in relax or caps["personal_caps"][i] is None else caps["personal_caps"][i]-personal[i] for i in ids}}
