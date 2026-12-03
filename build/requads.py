"""Rebuild Quads (Links) grids from a given day onward with the current catalog and variety rules.

Days before KEEP stay exactly as published. Later days have not been played yet, so they can change.
New grids never repeat a group from the kept days, and player use carries on from them.
The practice grid is rebuilt too (it never matches a daily group).

    SHOOTAROUND_RAW=... [SHOOTAROUND_ERA=modern] python3 requads.py nba|nfl|nhl|mlb|soccer KEEP
"""
import os, sys, json, collections

sport, KEEP = sys.argv[1], int(sys.argv[2])
ERA = os.environ.get("SHOOTAROUND_ERA", "all")
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..")
fname = f"{sport}.json" if ERA == "all" else f"{sport}-{ERA}.json"
path = os.path.join(OUT, fname)
D = json.load(open(path, encoding="utf-8"))
kept = D["knecht"][:KEEP]
n = len(D["knecht"]) - KEEP
levels = [z["lvl"] for z in D["knecht"][KEEP:]]
import knecht

if sport == "nba":
    from common import load, per_game
    def recency(to):
        return 1.0 if to >= 2016 else .85 if to >= 2010 else .7 if to >= 2004 else .55 if to >= 1998 else .42 if to >= 1992 else .3
    def fame(p):   # same as build.py
        pg = per_game(p)
        return (p["allstar"]*4 + p["allnba"]*2 + pg["ppg"] + pg["g"]/100 + len(p["awards"])*4 + p["hof"]*6 + p["rings"]) * recency(p["to"])
    P = load()
    if ERA == "modern":
        P = {k: v for k, v in P.items() if (v["from"] + v["to"]) / 2 >= 2010}
    dup = {nm for nm, k in collections.Counter(p["name"] for p in P.values() if p["from"] >= 1980).items() if k > 1}
    pid = {p["name"]: p["id"] for p in P.values() if p["name"] not in dup}
    kw = dict(sizes=(240, 400, 580))
else:
    import build_sport as S
    cfg = S.CFG[sport]; P = cfg["load"]()
    dup = {nm for nm, k in collections.Counter(p["name"] for p in P.values() if p["from"] >= cfg["era_from"] - 10).items() if k > 1}
    for p in P.values(): p["fame"] = p.get("fame0", p["fame"]); p["fame0"] = p["fame"]; p["fame"] = p["fame0"] * S.recency(p["to"])
    if ERA == "modern":
        P = {k: v for k, v in P.items() if (v["from"] + v["to"]) / 2 >= S.MODERN_FROM}
    era = [p for p in P.values() if p["from"] >= cfg["era_from"] and p["name"] not in dup and p["stats"] is not None and p["role"]]
    era.sort(key=lambda p: p["fame"], reverse=True)
    era_ids = {p["id"] for p in era[:1600]}
    retired_ids = {p["id"] for p in era if p["to"] <= cfg["retired_to"]} & era_ids
    cats = S.catalog(sport, cfg, P, era_ids, retired_ids)
    fame = lambda p: p["fame"]
    pid = {p["name"]: p["id"] for p in era}
    kw = dict(cats=cats, era=list(era_ids), active_to=cfg["active_to"], sizes=(240, 400, 580),
              static=S.STATIC, weight=S.WEIGHT, type_w=S.TYPE_W)

avoid = {frozenset(pid.get(nm) for nm in g["p"]) for z in kept for g in z["groups"]}
prior = collections.Counter(pid.get(nm) for z in kept for g in z["groups"] for nm in g["p"])
seed = 7000 + sum(map(ord, fname))
new, rep = knecht.generate(P, fame, levels, n, seed=seed, avoid_groups=avoid, prior_use=prior, **kw)
print(rep, flush=True)

# practice: one medium grid that shares no group with any daily grid
daily = {frozenset(g["p"]) for z in kept + new for g in z["groups"]}
daily_ids = {frozenset(pid.get(nm) for nm in g) for g in daily}
for s in range(seed + 100, seed + 200):
    pr, _ = knecht.generate(P, fame, [1], 1, seed=s, avoid_groups=daily_ids, **kw)
    if not any(frozenset(g["p"]) in daily for g in pr[0]["groups"]): break
D["knecht"] = kept + new
D.setdefault("practice", {})["knecht"] = pr[0]
json.dump(D, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
types = collections.Counter(g["type"] for z in new for g in z["groups"])
two = sum(1 for z in new if [g["type"] for g in z["groups"]].count("team") > 1)
print(f"{fname}: kept {KEEP}, rebuilt {n}; grids with 2 team groups: {two}; per grid:",
      ", ".join(f"{t} {c / n:.2f}" for t, c in types.most_common()), flush=True)
