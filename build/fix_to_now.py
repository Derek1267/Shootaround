"""One-off: published hints said "<first season> to now" for anyone who played in the last season on record.
Players retire in the off-season (Westbrook and Lowry both did in summer 2026), so hints now always name the
last season on record. "to now" in a hint becomes "to <last season in the data>" (or just that season)."""
import json, glob, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LAST = {"nba": "2025–26", "nhl": "2025–26", "nfl": "2025", "mlb": "2025", "soccer": "2025–26"}
fix = lambda s, last: s if not s.endswith(" to now") else (last if s[:-7] == last else s[:-7] + " to " + last)
total = 0
for path in sorted(glob.glob(os.path.join(ROOT, "*.json"))):
    name = os.path.basename(path)
    sport = name.split("-")[0].split(".")[0]
    if sport not in LAST: continue
    D = json.load(open(path, encoding="utf-8")); n = 0
    entries = list(D.get("journeyman", [])) + list(D.get("statline", [])) + list((D.get("practice") or {}).values())
    for e in entries:
        h = e.get("h") if isinstance(e, dict) else None
        if not h: continue
        for k in ("seasons", "years"):
            if isinstance(h.get(k), str) and h[k].endswith(" to now"):
                h[k] = fix(h[k], LAST[sport]); n += 1
    if n:
        json.dump(D, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"{name}: {n} hints"); total += n
left = sum(len(re.findall(r'"(?:seasons|years)":"[^"]* to now"', open(p, encoding="utf-8").read())) for p in glob.glob(os.path.join(ROOT, "*.json")))
print("fixed", total, "| still saying 'to now':", left)
