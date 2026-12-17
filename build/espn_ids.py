"""Add ESPN player ids to each sport's mix set, so the site can link headshots straight from ESPN.

    python3 get_espn.py nba nfl nhl mlb   # matches names to ESPN ids -> raw-data/espn/<sport>.json (slow, network)
    python3 espn_ids.py                    # writes D["espn"] = {name: id} into sets/<sport>-mix.json
    python3 split.py                       # the ids land in data/<sport>-mix.core.json

Only ids where ESPN has a headshot are kept. Nothing is downloaded or stored: the page builds
https://a.espncdn.com/i/headshots/<sport>/players/full/<id>.png and shows initials if ESPN has no picture.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, SETS = HERE.parent / "raw-data" / "espn", HERE / "sets"

for sport in sys.argv[1:] or ["nba", "nfl", "nhl", "mlb"]:
    src, dst = RAW / f"{sport}.json", SETS / f"{sport}-mix.json"
    ids = {n: str(i) for n, i in sorted(json.loads(src.read_text()).items()) if i}
    D = json.loads(dst.read_text())
    D["espn"] = ids
    dst.write_text(json.dumps(D, ensure_ascii=False, separators=(",", ":")))
    print(f"{sport}: {len(ids)} players with ESPN headshots")
