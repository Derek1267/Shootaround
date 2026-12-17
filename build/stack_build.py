"""Stack: five players a day to put in order on one career list (most at the top).

Reads the career lists that Pinpoint already stores (golfLists) and writes into the puzzle file (<set>.json):
  stack           one puzzle per day: {lvl, s: list key, n: [five names, most first], o: [the order they're shown in]}
  practice.stack  one medium puzzle, never the same five as a daily one

Lists are Pinpoint's (NBA, NHL and MLB are the real all-time lists), but Stack only picks the era's own players
(marked p on the list: since 1980, or 1975 for MLB, or the modern era), so nobody from the 1890s turns up.
Difficulty follows the shared weekday schedule (the same lvl as Quads):
  easy    five players from the top 40 of the list, each at least 10% apart
  medium  top 100, at least 6% apart
  hard    top 200, at least 3% apart
No ties, a list isn't used two days running, and a player isn't reused within 10 days (relaxed only if stuck).

  python3 stack_build.py <set file stem>…   e.g. python3 stack_build.py nba nba-modern soccer
  --keep N leaves the first N days exactly as they are (for re-runs after days have been published).
"""
import os, sys, json, random, argparse

ap = argparse.ArgumentParser(); ap.add_argument("sets", nargs="+"); ap.add_argument("--keep", type=int, default=0)
A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "sets")
BAND = {0: (40, .10), 1: (100, .06), 2: (200, .03)}


def build(stem):
    path = os.path.join(ROOT, stem + ".json")
    D = json.load(open(path, encoding="utf-8"))
    lists = D["golfLists"]["lists"]
    global MODERN; MODERN = stem.endswith("-modern")
    keys = list(lists)                               # Pinpoint's order: the main lists first
    weights = [3 if i < 3 else 2 if i < 6 else 1 for i in range(len(keys))]
    levels = [z["lvl"] for z in D["knecht"]]

    def make(rng, lvl, recent, used, avoid=(), modern=True):
        for tries in range(4000):
            relax = tries > 1500
            key = rng.choices(keys, weights=weights)[0]
            if key in recent[-2:] and not relax: continue
            L = lists[key]; top, gap = BAND[lvl]; top = min(top, len(L["n"]))
            names = None
            pf, mf = L.get("p", [1] * len(L["n"])), L.get("m")
            if mf is not None:                       # the mixed set: five modern players 85% of the time, five older ones otherwise
                mine = [j for j in range(len(L["n"])) if pf[j] and mf[j] == (1 if modern else 0)]
            else: mine = [j for j in range(len(L["n"])) if pf[j]]   # only the era's own players (p)
            ok = [j for j in mine[:top] if L["v"][j] > 0]
            nxt = {}; reach = {}
            for j in reversed(ok):                   # reach[j]: the longest chain that can start at j (greedy is optimal here)
                k = next((k for k in ok if k > j and L["v"][k] <= L["v"][j] * (1 - gap)), None)
                nxt[j] = k; reach[j] = 1 + (reach[k] if k is not None else 0)
            for _ in range(40):                      # build five top-down, each pick leaving room for the rest
                idx, need = [], 5
                pool = [j for j in ok if reach[j] >= need]
                while need and pool:
                    j = rng.choice(pool); idx.append(j); need -= 1
                    pool = [k for k in ok if k > j and L["v"][k] <= L["v"][j] * (1 - gap) and reach[k] >= need]
                if len(idx) < 5: break               # this list can't hold five at this level
                cand = [L["n"][i] for i in idx]
                if not relax and any(n in used for n in cand): continue
                if frozenset(cand) in avoid: continue
                names = cand; break
            if names is None: continue
            for _ in range(50):                      # shown order: never already sorted, at most one in its right spot
                o = list(range(5)); rng.shuffle(o)
                if sum(1 for k, j in enumerate(o) if k == j) <= 1: break
            return {"lvl": lvl, "s": key, "n": names, "o": o}
        raise SystemExit(f"{stem}: could not place a stack")

    rng = random.Random(f"stack:{stem}")
    old = D.get("stack", [])[:A.keep]
    days, recent, used_at = list(old), [d["s"] for d in old], []
    for d in old: used_at.append(set(d["n"]))
    for i in range(len(old), len(levels)):
        used = set().union(*used_at[-10:]) if used_at else set()
        d = make(rng, levels[i], recent, used, modern=rng.random() < .85)
        days.append(d); recent.append(d["s"]); used_at.append(set(d["n"]))
    daily = {frozenset(d["n"]) for d in days}
    D["stack"] = days
    D.setdefault("practice", {})["stack"] = make(random.Random(f"stack-practice:{stem}"), 1, [], set(), daily)
    json.dump(D, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print(f"{stem}.json: {len(days)} stacks, lists {dict(Counter(d['s'] for d in days))}")


for s in A.sets: build(s)
