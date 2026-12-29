"""Reproducible isolated specialist fixtures and assertions. Run from any directory."""
import argparse
import copy
from world import World, DATA, SOLUTION, read, write, dates, empty_days, travelers
from budget import BudgetAgent
from logistics import LogisticsAgent
from itinerary import ItineraryAgent
from validator import ConstraintAgent

STAGE=SOLUTION/"stage3-agents"

def base(s,city,hotel,transport_ids):
    ids=list(travelers(s))
    ds=dates(s)
    return {"scenario_id":s["scenario_id"],"status":"feasible","destination":city,"traveler_ids":ids,
            "transport":[{"transport_id":t,"date":date.isoformat(),"traveler_ids":ids} for t,date in zip(transport_ids,(ds[0],ds[-1]))],
            "lodging":[{"hotel_id":hotel,"check_in":ds[0].isoformat(),"check_out":ds[-1].isoformat(),"rooms":[
                {"room_type":"double","traveler_ids":["ran","dana"]},{"room_type":"double","traveler_ids":["noa","yael"]},
                {"room_type":"single","traveler_ids":["itai"]}]}],
            "days":empty_days(s),"documents":[],"tradeoffs":[]}

def save(name,inp,out,observed):
    write(STAGE/name/"test_input.json",inp)
    write(STAGE/name/"test_output.json",{"result":out,"learned":observed})
    print(name,"passed",flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--no-model",action="store_true")
    args=parser.parse_args()
    w=World();s2=read(DATA/"scenarios/s2.json");s3=read(DATA/"scenarios/s3.json")
    b=BudgetAgent(w);v=ConstraintAgent(w)
    p=base(s2,"ETH","H-ETH-1",["T-ETH-B1","T-ETH-R2"])
    # Budget runs by itself on a fixed proposal.
    report=b.evaluate(s2,p)
    assert report["total"]==11600 and report["per_traveler"]["ran"]==2200 and report["approved"]
    save("budget",{"scenario":s2,"plan":p,"relaxes":[]},report,
         "Each double room is split between two occupants; transport, local transport and all remaining caps are explicit.")
    # Logistics independently chooses among two known, already approved candidates.
    p2=base(s2,"ETH","H-ETH-2",["T-ETH-B1","T-ETH-R2"])
    report2=b.evaluate(s2,p2)
    candidates=[(p,report),(p2,report2)]
    l=LogisticsAgent(w,not args.no_model)
    (chosen,chosen_budget),meta=l.select(s2,candidates)
    assert chosen in [p,p2] and chosen["lodging"][0]["hotel_id"]=="H-ETH-1"
    save("logistics",{"scenario":s2,"candidates":[{"plan":a,"budget_report":c} for a,c in candidates]},
         {"selected_plan":chosen,"decision":meta},
         "Model may rank only approved candidates; quiet preference and candidate index are guarded.")
    # Itinerary alone receives the fixed base and precomputed balance.
    i=ItineraryAgent(w,not args.no_model)
    scheduled,meta=i.plan(s2,p,report)
    assert b.evaluate(s2,scheduled)["approved"] and v.evaluate(s2,scheduled)["approved"]
    assert any(a["category"]=="nightlife" for d in scheduled["days"] for x in d["items"] for a in [w.activities[x["activity_id"]]])
    save("itinerary",{"scenario":s2,"approved_base":p,"budget_report":report},
         {"plan":scheduled,"decision":meta},"Priority list from the model is constrained by real opening hours, access, food and per-person balances; Saturday closures are respected.")
    # Validator isolated negative test: passport, hotel steps, food, closed museum.
    invalid=base(s3,"ATH","H-ATH-1",["T-ATH-F1","T-ATH-R2"])
    invalid["days"][1]["items"]=[
        {"activity_id":"A-ATH-02","start":"10:00","end":"12:00","traveler_ids":invalid["traveler_ids"]},
        {"activity_id":"A-ATH-07","start":"13:00","end":"14:00","traveler_ids":invalid["traveler_ids"]},
        {"activity_id":"A-ATH-01","start":"14:30","end":"17:30","traveler_ids":invalid["traveler_ids"]}]
    verdict=v.evaluate(s3,invalid)
    for prefix in ("passport:","steps:","activity:","dietary:"):
        assert any(x.startswith(prefix) for x in verdict["violations"]),prefix
    assert not verdict["approved"]
    save("constraints",{"scenario":s3,"plan":invalid,"relaxes":[]},verdict,
         "Independent veto catches multiple simultaneous failures even when the proposal looks plausible.")
    # Additional regression: unknown catalog ID, missing traveler, and exact cost caps.
    bad=copy.deepcopy(p);bad["days"][1]["items"]=[{"activity_id":"FAKE","start":"10:00","end":"12:00","traveler_ids":["noa"]}]
    assert not v.evaluate(s2,bad)["approved"]
    bad=copy.deepcopy(p);bad["transport"][0]["traveler_ids"]=["noa"]
    assert not v.evaluate(s2,bad)["approved"]
    tight=copy.deepcopy(s2);tight["group_budget_ils"]=100
    assert not b.evaluate(tight,p)["approved"]
    print("All isolated assertions and regression checks passed.")
if __name__=="__main__":main()
