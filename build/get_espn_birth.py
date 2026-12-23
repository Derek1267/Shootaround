"""Birthplaces for NBA players from ESPN's athlete records (for the Quads "Born in ..." links).

    python3 get_espn_birth.py   -> ../raw-data/espn/nba-birth.json {name: {"country": ..., "state": ..., "city": ...}}
Needs ../raw-data/espn/nba.json (get_espn.py). Players without an ESPN id have no birthplace, so a birthplace grid
never shows them (see funcats.py).
"""
import os, json, concurrent.futures as cf
from get_espn import get, RAW
ids = {n: i for n, i in json.load(open(os.path.join(RAW, "espn", "nba.json"))).items() if i}
def one(item):
    n, i = item
    d = get(f"https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/athletes/{i}") or {}
    b = d.get("birthPlace") or {}
    return n, {"country": b.get("country"), "state": b.get("state"), "city": b.get("city")} if b.get("country") else None
with cf.ThreadPoolExecutor(8) as ex:
    out = dict(ex.map(one, ids.items()))
json.dump(out, open(os.path.join(RAW, "espn", "nba-birth.json"), "w"), ensure_ascii=False, indent=0)
print(len(out), "players,", sum(1 for v in out.values() if v), "with a birthplace")
