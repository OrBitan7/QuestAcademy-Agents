"""Stage 1: intentionally simple single-agent experiment; store untouched raw output."""
from world import World,DATA,SOLUTION,read,write
from model import ask,MODEL
import json, argparse
PROMPT = """You are one travel-planning AI agent. Based on the supplied scenario and travel catalog, plan a complete five-day trip for the five travelers. Respect their constraints, wishes, dates, and budgets. Choose only catalog IDs. Return a JSON trip_plan with scenario_id, status, destination, traveler_ids, transport [{transport_id,date,traveler_ids}], lodging [{hotel_id,check_in,check_out,rooms:[{room_type,traveler_ids}]}], days [{date,items:[{activity_id,start,end,traveler_ids}]}], documents [{doc_id,traveler_ids}], budget {total}, tradeoffs. If infeasible, explain and give alternatives. No external information."""
def payload(w,s):
    # Compact columns preserve all relevant facts while avoiding irrelevant prose.
    def table(data,keys):
        return {"columns":keys,"rows":[[d[k] for k in keys] for d in data.values()]}
    return {"scenario":s,"rules":w.rules,
            "transport":table(w.transport,["id","city","direction","mode","depart","arrive","price_pp","days"]),
            "hotels":table(w.hotels,["id","city","name","steps","quiet","room_price_per_night"]),
            "activities":table(w.activities,["id","city","name","category","price_pp","duration_min","days","open","close","hours_override","steps","quiet","vegetarian_ok","notes"])}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--scenario",choices=["s2","s3"])
    args=parser.parse_args()
    stage=SOLUTION/"stage1-single-agent"
    for sid in ([args.scenario] if args.scenario else ["s2","s3"]):
        s=read(DATA/f"scenarios/{sid}.json")
        data=payload(World(),s)
        write(stage/f"input_{sid}.json",data)
        print("Running baseline",sid,MODEL,flush=True)
        raw=ask(PROMPT,data,tokens=1900,context=8192)
        (stage/f"raw_output_{sid}.txt").write_text(raw+"\n",encoding="utf-8")
        try:write(stage/f"output_{sid}.json",json.loads(raw))
        except json.JSONDecodeError:pass
        print("Saved",sid, len(raw),"characters",flush=True)
if __name__=="__main__":main()
