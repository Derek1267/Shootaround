"""Checks every Stack puzzle: five names on the list, strictly in order (no ties), the shown order is a real
shuffle (not already sorted), and the practice puzzle isn't one of the daily ones.  Exit code 1 on any problem."""
import os, json, glob

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sets")
bad = 0
for path in sorted(glob.glob(os.path.join(ROOT, "*.json"))):
    if not os.path.exists(os.path.join(ROOT, "hl-" + os.path.basename(path))): continue
    D = json.load(open(path, encoding="utf-8")); name = os.path.basename(path)
    if "stack" not in D: print(f"{name}: no stack"); bad += 1; continue
    lists = D["golfLists"]["lists"]
    def check(d, where):
        global bad
        L = lists.get(d["s"])
        if not L: print(f"{name} {where}: unknown list {d['s']}"); bad += 1; return
        at = {n: i for i, n in enumerate(L["n"])}
        if len(d["n"]) != 5 or len(set(d["n"])) != 5 or any(n not in at for n in d["n"]):
            print(f"{name} {where}: names not on the list"); bad += 1; return
        v = [L["v"][at[n]] for n in d["n"]]
        if any(a <= b for a, b in zip(v, v[1:])): print(f"{name} {where}: not strictly in order {v}"); bad += 1
        if sorted(d["o"]) != list(range(5)) or d["o"] == list(range(5)): print(f"{name} {where}: bad shown order"); bad += 1
    for i, d in enumerate(D["stack"]): check(d, f"day {i + 1}")
    check(D["practice"]["stack"], "practice")
    if frozenset(D["practice"]["stack"]["n"]) in {frozenset(d["n"]) for d in D["stack"]}:
        print(f"{name}: practice repeats a daily stack"); bad += 1
    if len(D["stack"]) != len(D["knecht"]): print(f"{name}: {len(D['stack'])} stacks for {len(D['knecht'])} days"); bad += 1
    print(f"{name}: {len(D['stack'])} stacks, {'OK' if not bad else 'problems'}")
raise SystemExit(1 if bad else 0)
