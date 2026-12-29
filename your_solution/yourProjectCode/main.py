"""CLI run: python3 your_solution/yourProjectCode/main.py [--scenario s2] [--no-model]."""
import argparse
from world import DATA,SOLUTION,read,write
from orchestrator import TravelAgent

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--scenario",choices=["s1","s2","s3","s4"],default=None)
    parser.add_argument("--no-model",action="store_true",help="Explicit deterministic fallback, for offline checks")
    parser.add_argument("--output-dir",default=str(SOLUTION/"outputs"))
    args=parser.parse_args()
    from pathlib import Path
    out=Path(args.output_dir)
    for path in sorted((DATA/"scenarios").glob("s*.json")):
        s=read(path)
        if args.scenario and s["scenario_id"]!=args.scenario:continue
        p,t=TravelAgent(enabled=not args.no_model).run(s)
        sid=s["scenario_id"]
        write(out/f"trip_plan_{sid}.json",p);write(out/f"trace_{sid}.json",t)
        print(sid,p["status"],p.get("destination","alternatives"),p.get("budget",{}).get("total"),flush=True)
if __name__=="__main__":main()
