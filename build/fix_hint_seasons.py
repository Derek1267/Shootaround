"""Set the 'seasons'/'years' hint for players who played in the last season on record:
active players read '<first> to now'; players listed in retired.json end at their real last season.
Safe to re-run after editing retired.json."""
import json, glob, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "sets")
R = json.load(open(os.path.join(HERE, "retired.json"), encoding="utf-8"))
LAST = {"nba": "2025–26", "nhl": "2025–26", "nfl": "2025", "mlb": "2025"}
def fix(name, s, sport):
    m = re.fullmatch(r"(.+?) to (now|" + re.escape(LAST[sport]) + r")", s) or (re.fullmatch(re.escape(LAST[sport]), s) and re.fullmatch(r"(.+?)()", s))
    if not m: return s
    first = m.group(1)
    end = R.get(sport, {}).get(name)
    if end is None: return f"{first} to now"
    return end if first == end else f"{first} to {end}"
n = 0
for path in sorted(glob.glob(os.path.join(ROOT, "*.json"))):
    sport = os.path.basename(path).split("-")[0].split(".")[0]
    if sport not in LAST: continue
    D = json.load(open(path, encoding="utf-8")); ch = 0
    for e in list(D.get("journeyman", [])) + list(D.get("statline", [])) + [v for v in (D.get("practice") or {}).values() if isinstance(v, dict)]:
        h = e.get("h") or {}
        for k in ("seasons", "years"):
            if isinstance(h.get(k), str):
                new = fix(e["n"], h[k], sport)
                if new != h[k]: h[k] = new; ch += 1
    if ch: json.dump(D, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); n += ch
    print(os.path.basename(path), ch)
print("changed", n)
