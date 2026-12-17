"""Check every Golf hole against its list, independently of golf_build.py.

  rank hole:  the answer's competition rank on the list equals the target, and nobody else shares that spot
  value hole: the answer is the single closest player to the target
  clues:      never name the answer; a value hole never shows the answer's own total
  practice:   never the same hole as a daily one
  all-time:   NBA, NHL and MLB lists match real all-time lists (spot checks below); NFL and soccer have no "who is #N" holes;
              the answer is always a player from the set's era (marked p on the list)
Run: python3 verify_golf.py   (exit code 1 on any problem)
"""
import json, glob, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sets")
bad = 0
for f in sorted(glob.glob(os.path.join(ROOT, "*.json"))):
    name = os.path.basename(f)
    if name.startswith("hl-") or name in ("version.json",) or not os.path.exists(os.path.join(ROOT, "hl-" + name)): continue
    D = json.load(open(f, encoding="utf-8"))
    if "golf" not in D: print(f"{name}: no golf"); bad += 1; continue
    L, holes = D["golfLists"]["lists"], D["golf"]
    errs = []
    full = D["golfLists"].get("full")
    ANCHORS = {"nba": [("g", 2, "Robert Parish"), ("pts", 2, "Kareem Abdul-Jabbar")], "nhl": [("p", 1, "Wayne Gretzky")],
               "mlb": [("hr", 3, "Babe Ruth"), ("hr", 2, "Hank Aaron")]}
    for key, at, who in ANCHORS.get(name.split("-")[0].split(".")[0], []):
        n = L[key]["n"]
        if len(n) < at or n[at - 1] != who: errs.append(f"{L[key]['l']}: #{at} should be {who}, is {n[at - 1] if len(n) >= at else '-'}")
    if name.startswith("nba") and "Wilt Chamberlain" not in L["pts"]["n"]: errs.append("career points is missing Wilt Chamberlain")
    if len(holes) != len(D["journeyman"]): errs.append(f"{len(holes)} holes for {len(D['journeyman'])} days")
    for lst in L.values():
        if any(lst["v"][i] < lst["v"][i + 1] for i in range(len(lst["v"]) - 1)): errs.append(f"{lst['l']} not sorted")
        if len(set(lst["n"])) != len(lst["n"]): errs.append(f"{lst['l']} has a repeated name")
    seen = set()
    for i, h in enumerate(holes + [D["practice"]["golf"]]):
        tag = f"day {i + 1}" if i < len(holes) else "practice"
        lst = L[h["s"]]; v = lst["v"]
        if h["a"] not in lst["n"]: errs.append(f"{tag}: answer not on list"); continue
        j = lst["n"].index(h["a"])
        if not full and h["k"] == "rank": errs.append(f"{tag}: rank hole on a list that isn't all-time")
        if not lst.get("p", [1] * len(lst["n"]))[j]: errs.append(f"{tag}: {h['a']} isn't from this era")
        rank = 1 + sum(1 for x in v if x > v[j])
        if h["k"] == "rank":
            if rank != h["t"]: errs.append(f"{tag}: {h['a']} is #{rank}, hole says #{h['t']}")
            if v.count(v[j]) > 1: errs.append(f"{tag}: #{h['t']} is a tie")
        else:
            d = sorted((abs(x - h["t"]), k) for k, x in enumerate(v))
            if d[0][1] != j or d[0][0] == d[1][0]: errs.append(f"{tag}: {h['a']} is not the single closest to {h['t']}")
        if h["av"] != v[j] or h["ar"] != rank: errs.append(f"{tag}: stored total/rank wrong")
        texts = " ".join(c["v"] for c in h["c"])
        first, last = h["a"].split(" (")[0].split()[0], h["a"].split(" (")[0].split()[-1]
        if last in texts.split() or h["a"].split(" (")[0] in texts: errs.append(f"{tag}: a clue names the answer")
        if h["k"] == "value" and (any(c["l"] == "His total" for c in h["c"]) or f"{v[j]:,} {lst['u']}" in texts): errs.append(f"{tag}: a value hole shows the answer's total")
        if len(h["c"]) != 6: errs.append(f"{tag}: {len(h['c'])} clues")
        key = (h["s"], h["k"], h["t"])
        if i == len(holes) and key in seen: errs.append("practice repeats a daily hole")
        seen.add(key)
    print(f"{name}: {len(holes)} holes, {'OK' if not errs else str(len(errs)) + ' problems'}")
    for e in errs[:8]: print("   ", e)
    bad += len(errs)
sys.exit(1 if bad else 0)
