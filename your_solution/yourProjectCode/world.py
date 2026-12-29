"""Grounded data and primitive utilities. The source package is read-only."""
import json
import calendar
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "instructions_and_data"
SOLUTION = REPO / "your_solution"

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

class World:
    def __init__(self):
        self.rules = read(DATA / "data/rules.json")
        self.transport = {x["id"]: x for x in read(DATA / "data/transport.json")}
        self.hotels = {x["id"]: x for x in read(DATA / "data/hotels.json")}
        self.activities = {x["id"]: x for x in read(DATA / "data/activities.json")}

def dates(s):
    start, end = (date.fromisoformat(s["trip"][k]) for k in ("start_date", "end_date"))
    return [start + timedelta(days=i) for i in range((end-start).days+1)]

def weekday(d):
    return ("mon","tue","wed","thu","fri","sat","sun")[d.weekday()]

def minutes(t):
    h, m = map(int, t.split(":"))
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError("Invalid time " + t)
    return 60*h+m

def clock(m):
    return f"{m//60:02d}:{m%60:02d}"

def add_months(d, n):
    year, month = divmod(d.year*12+d.month-1+n,12)
    return date(year, month+1, min(d.day, calendar.monthrange(year, month+1)[1]))

def hours(a, d):
    return tuple(map(minutes, a.get("hours_override", {}).get(weekday(d), [a["open"], a["close"]])))

def travelers(s):
    return {t["id"]:t for t in s["travelers"]}

def empty_days(s):
    return [{"date":d.isoformat(),"items":[]} for d in dates(s)]

def time_bounds(w, s, p):
    ds = dates(s)
    dest = w.rules["destinations"][p["destination"]]
    transfer = dest["transfer_min"]
    out, ret = [w.transport[x["transport_id"]] for x in p["transport"]]
    buf = w.rules["timing"]["flight_checkin_buffer_min" if ret["mode"]=="flight" else "bus_buffer_min"]
    return {d: (max(8*60,minutes(out["arrive"])+transfer) if d==ds[0] else 8*60,
                minutes(ret["depart"])-buf-transfer if d==ds[-1] else 23*60+30) for d in ds}
