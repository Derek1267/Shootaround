"""Carry rebuilt Quads grids into the one-set-per-sport files (<sport>-mix.json).

After `requads.py <sport> KEEP` has been run for both eras, each later day of the mixed set takes the new grid from the
same era it used before (about one day in seven is an older-players grid). Days before KEEP are untouched.
--swap "nba:78,145" uses the other era's new grid on those (1-based) days, for grids the All-time checkers reject.

    python3 requads_mix.py <folder with the sets from before the rebuild, -mix files included> KEEP sport... [--swap "..."]
"""
import os, sys, json, argparse
ap = argparse.ArgumentParser(); ap.add_argument("old"); ap.add_argument("keep", type=int); ap.add_argument("sports", nargs="+"); ap.add_argument("--swap", default="")
A = ap.parse_args()
SETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sets")
SWAP = {s: {int(x) - 1 for x in d.split(",")} for s, d in (t.split(":") for t in A.swap.split())}
ld = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
for s in A.sports:
    X = ld(SETS, f"{s}-mix.json"); O = ld(A.old, f"{s}-mix.json")["knecht"]      # O: the merged grids before the rebuild
    om, oa = ld(A.old, f"{s}-modern.json")["knecht"], ld(A.old, f"{s}.json")["knecht"]
    nm, na = ld(SETS, f"{s}-modern.json")["knecht"], ld(SETS, f"{s}.json")["knecht"]
    older = 0
    for i in range(A.keep, len(X["knecht"])):
        was_old = O[i] == oa[i] and O[i] != om[i]
        if i in SWAP.get(s, ()): was_old = not was_old
        X["knecht"][i] = na[i] if was_old else nm[i]; older += was_old
    json.dump(X, open(os.path.join(SETS, f"{s}-mix.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{s}-mix.json: days {A.keep + 1}+ rebuilt, {older} of {len(X['knecht']) - A.keep} from the All-time grids")
