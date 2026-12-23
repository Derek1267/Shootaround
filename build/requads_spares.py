"""After requads_mix.py: fix merged-set Quads days (from KEEP on) that
  - fail the All-time checks (verify.py / verify_sport.py rules),
  - repeat a group used on another day, or
  - bring a jersey number back too soon: the same "Wore No. X" within 45 days, or sharing more than two players
    with an earlier group for that number, or any jersey group within four days (the two eras' grids were built
    separately, so they can collide).
Each is replaced with an unused rebuilt grid (either era) of the same level that passes all three. The practice grid too.

    PYTHONPATH=. python3 requads_spares.py nba|nfl|nhl|mlb [KEEP=28]
"""
import json, collections, sys, os
sport = sys.argv[1]; KEEP = int(sys.argv[2]) if len(sys.argv) > 2 else 28
SETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sets")
from knecht import count_solutions
if sport == "nba":
    from common import load, per_game, nba_fame
    from knecht import build_catalog
    P = load(); modern = {k: v for k, v in P.items() if (v["from"] + v["to"]) / 2 >= 2010}
    cats = {c["label"]: c for c in build_catalog(P, nba_fame)}
    for c in build_catalog(modern, nba_fame):
        if "pick" in c and c["label"] in cats: cats[c["label"]]["pick"] |= c["pick"]
        elif "pick" in c: cats[c["label"]] = c
        if "pick" in c: cats[c["label"]]["m"] = cats[c["label"]]["m"] | {i for i, x in P.items() if any(c["label"] == f"Wore No. {n}" for v in (x.get("jersey") or {}).values() for n in v)}
    byname = collections.defaultdict(list)
    for pid, p in P.items():
        if p["from"] >= 1980: byname[p["name"]].append(pid)
    def pid_of(n, label):
        ids = byname[n]
        if len(ids) > 1: ids = [i for i in ids if i in cats[label]["m"]] or ids
        return max(ids, key=lambda i: per_game(P[i])["g"]) if ids else None
else:                                   # same as verify_sport.py with SHOOTAROUND_FILE (merged set)
    import build_sport as B
    cfg = B.CFG[sport]; P = cfg["load"]()
    for p in P.values(): p["fame"] = p["fame"] * B.recency(p["to"])
    dup = {n for n, k in collections.Counter(p["name"] for p in P.values() if p["from"] >= cfg["era_from"] - 10).items() if k > 1}
    era = [p for p in P.values() if p["from"] >= cfg["era_from"] and p["stats"] is not None and p["role"] and p["name"] not in dup]
    era_ids = {p["id"] for p in era}; retired_ids = {p["id"] for p in era if p["to"] <= cfg["retired_to"]}
    cats = {c["label"]: c for c in B.catalog(sport, cfg, P, era_ids, retired_ids)}
    MP = {k: x for k, x in P.items() if (x["from"] + x["to"]) / 2 >= B.MODERN_FROM}
    for c in B.catalog(sport, cfg, MP, era_ids & set(MP), retired_ids & set(MP)):
        if "pick" in c and c["label"] in cats: cats[c["label"]]["pick"] |= c["pick"]
        elif "pick" in c: cats[c["label"]] = dict(c, m={i for i in era_ids if any(c["label"] == f"Wore No. {n}" for v in (P[i].get("jersey") or {}).values() for n in v)})
    byname = collections.defaultdict(list)
    for pid, p in P.items():
        if pid in era_ids: byname[p["name"]].append(pid)
    def pid_of(n, label): return byname[n][0] if byname[n] else None

def ok(puz):
    if any(g["label"] not in cats for g in puz["groups"]): return False
    pids, chosen = [], []
    for g in puz["groups"]:
        c = cats[g["label"]]; chosen.append(c)
        for n in g["p"]:
            pid = pid_of(n, g["label"])
            if pid is None or pid not in c["m"] or ("pick" in c and pid not in c["pick"]): return False
            pids.append(pid)
    if len(set(pids)) != 16 or count_solutions(pids, chosen) != 1: return False
    fs = set(pids)
    if any(len(c["m"] & fs) != 4 for c in chosen): return False
    if any("known" in c and not fs <= c["known"] for c in chosen): return False
    if any(len(c.get("near", c["m"]) & fs) != 4 for c in chosen): return False    # nobody else on the board a fan could argue in
    return not any(len(c["m"] & fs) >= 4 for c in cats.values() if c not in chosen)

X = json.load(open(os.path.join(SETS, f"{sport}-mix.json"))); K = X["knecht"]
NM, NA = (json.load(open(os.path.join(SETS, f))) for f in (f"{sport}-modern.json", f"{sport}.json"))

import funcats
def soon_again(i, z, grids, gap=7):
    """a Dec 22 link back within a week (the two eras' grids were built separately, so they can collide)"""
    labs = {g["label"] for g in z["groups"] if g["type"] in funcats.HINT}
    return any(y and abs(i - j) < gap and j != i and labs & {h["label"] for h in y["groups"]} for j, y in enumerate(grids))

def jersey_clash(i, z, grids):
    for g in z["groups"]:
        if g["type"] != "jersey": continue
        if sum(1 for j, y in enumerate(grids) if y and j != i for h in y["groups"] if h["label"] == g["label"]) >= 3: return True   # a number at most 3 times
        for j, y in enumerate(grids):
            if j == i or y is None: continue
            for h in y["groups"]:
                if h["type"] == "jersey" and abs(i - j) < 4: return True          # at most one jersey grid every four days
                if h["label"] == g["label"] and (abs(i - j) < 45 or len(set(h["p"]) & set(g["p"])) > 2): return True
    return False

groups = collections.Counter(frozenset(g["p"]) for z in K for g in z["groups"])
bad = []
for i in range(KEEP, len(K)):
    if not ok(K[i]) or any(groups[frozenset(g["p"])] > 1 for g in K[i]["groups"]) or jersey_clash(i, K[i], K[:i]) or soon_again(i, K[i], K[:i]):
        bad.append(i)
        for g in K[i]["groups"]: groups[frozenset(g["p"])] -= 1
        K[i] = None                                     # free it, so later days are judged against what stays
print(f"{sport}: replacing days", [i + 1 for i in bad])
used = {json.dumps(z, sort_keys=True) for z in K if z}
spares = [z for src in (NM, NA) for z in src["knecht"][KEEP:] + [src["practice"]["knecht"]] if json.dumps(z, sort_keys=True) not in used]
lvl = {i: (NM["knecht"][i]["lvl"]) for i in bad}
def jersey_new(z):                                        # prefer spares that bring a number not used yet
    labs = {h["label"] for y in K if y for h in y["groups"] if h["type"] == "jersey"}
    return -sum(1 for g in z["groups"] if g["type"] == "jersey" and g["label"] not in labs)
for i in bad:
    for z in sorted(spares, key=jersey_new):
        if z["lvl"] == lvl[i] and not any(groups[frozenset(g["p"])] for g in z["groups"]) and not jersey_clash(i, z, K) and not soon_again(i, z, K) and ok(z):
            K[i] = z; spares.remove(z)
            for g in z["groups"]: groups[frozenset(g["p"])] += 1
            break
    else: print("  no spare for day", i + 1)
if not ok(X["practice"]["knecht"]) or any(groups[frozenset(g["p"])] for g in X["practice"]["knecht"]["groups"]):
    for z in spares:
        if not any(groups[frozenset(g["p"])] for g in z["groups"]) and ok(z): X["practice"]["knecht"] = z; print("  practice replaced"); break
assert all(K), "a day was left without a grid"
json.dump(X, open(os.path.join(SETS, f"{sport}-mix.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
