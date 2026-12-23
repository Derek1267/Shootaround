import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__))
RAW = _os.environ.get("SHOOTAROUND_RAW", _os.path.join(HERE, "..", "raw-data"))
OUT = _os.path.join(HERE, "sets")   # full puzzle files; the site loads the split copies in ../data
"""Independent check of nba.json against the raw data."""
import os as _e
SUFFIX = "" if _e.environ.get("SHOOTAROUND_ERA", "all") == "all" else "-" + _e.environ["SHOOTAROUND_ERA"]
import funcats
NEWLINK = lambda c: c["type"] in funcats.HINT or c["id"] in ("wp:job", "wp:two", "college:hbcu")   # links added Dec 22 (day 33 on)
import json, collections
from common import load, per_game, nba_fame
from knecht import build_catalog, count_solutions

P = load()
modern = {k: v for k, v in P.items() if (v["from"] + v["to"]) / 2 >= 2010}
if SUFFIX == "-modern":                       # mirror build.py: the modern catalog is built from modern players only
    P = modern
cats = {c["label"]: c for c in build_catalog(P, nba_fame)}
for c in build_catalog(modern, nba_fame):     # a jersey answer may be well known in either era's pool (the merged set uses both)
    if "pick" in c and c["label"] in cats: cats[c["label"]]["pick"] |= c["pick"]
    elif "pick" in c: cats[c["label"]] = c       # a number only the modern pool has enough well-known wearers of
    if "pick" in c: cats[c["label"]]["m"] = cats[c["label"]]["m"] | {i for i, x in P.items() if any(c["label"] == f"Wore No. {n}" for v in (x.get("jersey") or {}).values() for n in v)}
D = json.load(open(_e.environ.get("SHOOTAROUND_FILE") or _os.path.join(OUT, f"nba{SUFFIX}.json"), encoding="utf-8"))   # SHOOTAROUND_FILE: check another file (the merged set) against this era
byname = collections.defaultdict(list)
for pid, p in P.items():
    if p["from"] >= 1980: byname[p["name"]].append(pid)
def pid_of(n, label=None):
    ids = byname[n]
    if label and len(ids) > 1:
        ids = [i for i in ids if i in cats[label]["m"]] or ids
    return max(ids, key=lambda i: per_game(P[i])["g"])

errs = []
labels = collections.Counter(); retired_days = []; seen_groups = set(); dup_groups = 0; levels = collections.Counter()
for d, puz in enumerate(D["knecht"] + ([D["practice"]["knecht"]] if "practice" in D else [])):   # practice puzzle checked too
    names = [n for g in puz["groups"] for n in g["p"]]
    if len(set(names)) != 16: errs.append(f"k4 day {d}: duplicate names")
    levels[puz["lvl"]] += 1
    pids, chosen = [], []
    if any(g["label"] not in cats for g in puz["groups"]):          # an already-played day that uses a link retired since (Centers)
        retired_days.append(d); continue
    for g in puz["groups"]:
        c = cats[g["label"]]; chosen.append(c); labels[g["label"]] += 1
        for n in g["p"]:
            pid = pid_of(n, g["label"]); pids.append(pid)
            if pid not in c["m"]: errs.append(f"k4 day {d}: {n} is not in '{g['label']}'")
            if "pick" in c and pid not in c["pick"]: errs.append(f"k4 day {d}: {n} isn't a well-known No. for '{g['label']}'")
        key = frozenset(g["p"])
        if key in seen_groups: dup_groups += 1
        seen_groups.add(key)
    if sorted(g["tier"] for g in puz["groups"]) != [0, 1, 2, 3]: errs.append(f"k4 day {d}: tiers")
    if count_solutions(pids, chosen) != 1: errs.append(f"k4 day {d}: not unique")
    fs = set(pids)
    if any(len(c["m"] & fs) != 4 for c in chosen): errs.append(f"k4 day {d}: a link fits more than its four")
    for c in chosen:
        if len(c.get("near", c["m"]) & fs) != 4: errs.append(f"k4 day {d}: someone else could be argued into '{c['label']}'")
    if any("known" in c and not fs <= c["known"] for c in chosen): errs.append(f"k4 day {d}: jersey link with a player whose numbers aren't all on record")
    # jersey links arrived on day 29: earlier (played) grids were made without them
    if any(len(c["m"] & fs) >= 4 for c in cats.values() if c not in chosen and (d >= 28 or c["type"] != "jersey") and (d >= 30 or c["type"] != "wordplay") and (d >= 32 or not NEWLINK(c))): errs.append(f"k4 day {d}: another link fits four: " + ", ".join(c["label"] for c in cats.values() if c not in chosen and len(c["m"] & fs) >= 4))

for d, j in enumerate(D["journeyman"] + ([D["practice"]["journeyman"]] if "practice" in D else [])):   # practice puzzle checked too
    p = P[pid_of(j["n"])]
    if [s["t"] for s in j["path"]] != [s["full"].split()[-1] if not s["full"].endswith("Trail Blazers") else "Trail Blazers" for s in p["path"]]:
        errs.append(f"jm day {d}: path mismatch for {j['n']}")
names = {p["n"] for p in D["players"]}
for d, s in enumerate(D["statline"] + ([D["practice"]["statline"]] if "practice" in D else [])):   # practice puzzle checked too
    if s["n"] not in names: errs.append(f"sl day {d}: {s['n']} missing from player pool")

print("errors:", len(errs)); print("\n".join(errs[:20]))
if retired_days: print(f"skipped {len(retired_days)} played days with retired links (days {', '.join(str(x + 1) for x in retired_days)})")
print("k4 puzzles", len(D["knecht"]), "groups", 4 * len(D["knecht"]), "distinct groups", len(seen_groups), "repeat groups", dup_groups)
print("levels", dict(levels), "distinct labels", len(labels))
print("most used labels", labels.most_common(8))
print("types", collections.Counter(g["type"] for p in D["knecht"] for g in p["groups"]))
for d in (0, 1, 6):
    print(f"\n--- Knecht day {d + 1} ({D['levels'][D['knecht'][d]['lvl']]})")
    for g in D["knecht"][d]["groups"]:
        print(f"  [{g['tier']}] {g['label']}: {', '.join(g['p'])}")
print("\nJourneyman first week:", [(j["n"], D["levels"][j["lvl"]]) for j in D["journeyman"][:7]])
print("Stat Line first week:", [(s["n"], D["levels"][s["lvl"]]) for s in D["statline"][:7]])
