"""One puzzle set per sport: mostly modern players, with older players now and then (about 85/15).

The site used to offer two eras (Modern and All-time), each with its own 500 days. This merges them into
<sport>-mix.json and hl-<sport>-mix.json, which is all the site loads for NBA, NFL, NHL and MLB (soccer has one set already):

  days 1..KEEP   exactly the Modern puzzles (people have played them; saves and streaks carry over)
  later days     Modern, except about one day in seven per game, which takes the All-time puzzle for that day when
                 it's about older players (answer not in the modern pool; for Quads, Flip and Stack most of the players)

Every Modern puzzle used is re-checked against the bigger pool, and swapped when it fails:
  Journey   nobody else in the merged pool has the same team path (and no player again within 45 days)
Pinpoint and Stack are then rebuilt on the merged set (golf_build.py <sport> --era mix --keep 23, stack_build.py
<sport>-mix --keep 23): all-time lists, answers 85% modern players and 15% older.
Quads grids are checked afterwards with the All-time checkers (SHOOTAROUND_FILE=../{sport}-mix.json); pass their
failing days with --swap-quads "nfl:24,31 nhl:40" to use the All-time grid on those days.

  python3 merge_eras.py [--keep 23] [--swap-quads "..."]      then golf_build/stack_build --era mix, then
  python3 merge_eras.py --finish                                 (played days keep the lists they were played on)
Re-run it after rebuilding either era. Run split.py afterwards.
"""
import os, json, random, argparse, collections

ap = argparse.ArgumentParser(); ap.add_argument("--keep", type=int, default=23); ap.add_argument("--swap-quads", default=""); ap.add_argument("--finish", action="store_true")
A_ = ap.parse_args()
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sets")
SWAP = {s: {int(x) - 1 for x in days.split(",")} for s, days in (t.split(":") for t in A_.swap_quads.split())}
ld = lambda f: json.load(open(os.path.join(ROOT, f), encoding="utf-8"))


def merge(sport):
    M, A = ld(f"{sport}-modern.json"), ld(f"{sport}.json")
    HM, HA = ld(f"hl-{sport}-modern.json"), ld(f"hl-{sport}.json")
    modern = {p["n"] for p in M["players"]}
    for L in M["golfLists"]["lists"].values():
        modern |= {n for n, f in zip(L["n"], L.get("p", [1] * len(L["n"]))) if f}
    older = lambda names: sum(n not in modern for n in names) * 2 > len(names)          # most of them are older players

    X = dict(M); X["era"] = "mix"
    seen = set(); X["players"] = []
    for p in M["players"] + A["players"]:
        if p["n"] not in seen: seen.add(p["n"]); X["players"].append(p)
    X["golfLists"] = A["golfLists"]                                                       # the All-time lists cover both
    if X["golfLists"].get("full"): X["golfLists"] = dict(X["golfLists"], pool="All-time list")
    lists = X["golfLists"]["lists"]
    paths = collections.Counter(tuple(p["t"]) for p in X["players"])
    team_of = {p["n"]: tuple(p["t"]) for p in X["players"]}

    def ok(game, d):                                                                      # is this (modern) puzzle still fair here?
        if game == "journeyman": return paths[team_of.get(d["n"], ())] <= 1
        if game == "golf":
            L = lists.get(d["s"])
            if not L or d["a"] not in L["n"]: return False
            if d["k"] == "rank": return L["n"][d["t"] - 1] == d["a"] and L["v"].count(L["v"][d["t"] - 1]) == 1
            gaps = sorted(abs(v - d["t"]) for v in L["v"]); j = L["n"].index(d["a"])
            return abs(L["v"][j] - d["t"]) == gaps[0] and gaps[0] < gaps[1]
        if game == "stack":
            L = lists.get(d["s"])
            if not L or any(n not in L["n"] for n in d["n"]): return False
            v = [L["v"][L["n"].index(n)] for n in d["n"]]
            return all(a > b for a, b in zip(v, v[1:]))
        return True

    names = {"journeyman": lambda d: [d["n"]], "statline": lambda d: [d["n"]], "golf": lambda d: [d["a"]],
             "knecht": lambda d: [n for g in d["groups"] for n in g["p"]], "stack": lambda d: d["n"],
             "hl": lambda d: [x[k]["n"] for x in d for k in ("a", "b")]}
    report = {}
    for game in ("journeyman", "statline", "knecht", "hl"):                              # Pinpoint and Stack: golf_build/stack_build --era mix
        src_m, src_a = (HM["days"], HA["days"]) if game == "hl" else (M[game], A[game])
        out = list(src_m); rng = random.Random(f"mix:{sport}:{game}")
        old_days = []
        for start in range(A_.keep, len(out), 7):                                         # one older day per week, where there is one
            cand = [i for i in range(start, min(start + 7, len(out))) if older(names[game](src_a[i]))]
            if cand: old_days.append(rng.choice(cand))
        for i in old_days: out[i] = src_a[i]
        key = names[game] if game in ("journeyman", "statline", "golf") else None
        def near(i, n, span=45):                                                          # the same answer within 45 days
            return any(names[game](out[j])[0] == n for j in range(max(0, i - span), min(len(out), i + span + 1)) if j != i)
        swapped = [i for i in range(A_.keep, len(out)) if i not in old_days and not ok(game, out[i]) and ok(game, src_a[i])
                   and not (key and near(i, key(src_a[i])[0]))]
        if game == "knecht": swapped += sorted(SWAP.get(sport, set()) - set(old_days))
        for i in swapped: out[i] = src_a[i]
        if key:                                                                           # swaps can bring a player back too soon
            for i in range(A_.keep, len(out)):
                if near(i, key(out[i])[0]) and src_m[i] is not out[i] and ok(game, src_m[i]) and not near(i, key(src_m[i])[0]):
                    out[i] = src_m[i]
        spare = [d for d in src_a[A_.keep:] + src_m[A_.keep:] if ok(game, d)]
        for i in range(A_.keep, len(out)):                                                # unfair in both sets: any fair spare that isn't near
            if not ok(game, out[i]):
                for d in spare:
                    if d["lvl"] == out[i]["lvl"] and (not key or not near(i, key(d)[0])) and all(d is not o for o in out):
                        out[i] = d; break
        still = [i for i in range(A_.keep, len(out)) if not ok(game, out[i])]
        if key: report[game + " repeats<45d"] = sum(1 for i in range(A_.keep, len(out)) if near(i, key(out[i])[0]))
        if game == "hl": HM = dict(HM, days=out, era="mix")
        else: X[game] = out
        report[game] = (len(old_days), len(swapped), len(still))
    json.dump(X, open(os.path.join(ROOT, f"{sport}-mix.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(HM, open(os.path.join(ROOT, f"hl-{sport}-mix.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{sport}-mix.json: {len(X['players'])} players | per game (older days, swapped as unfair, still unfair): {report}")


def finish(sport):
    """After golf_build/stack_build --era mix: played days whose list changed (NFL's modern lists differ) keep
    pointing at the list they were played on, stored as '<key>@modern'."""
    X, M = ld(f"{sport}-mix.json"), ld(f"{sport}-modern.json")
    lists, moved = X["golfLists"]["lists"], 0
    for game in ("golf", "stack"):
        for i in range(A_.keep):
            d, m = X[game][i], M[game][i]
            if d != m: continue
            L, ML = lists.get(d["s"]), M["golfLists"]["lists"][d["s"]]
            if L and (L["n"], L["v"]) == (ML["n"], ML["v"]): continue
            k = d["s"] + "@modern"; lists[k] = {x: ML[x] for x in ("l", "u", "n", "v")}
            X[game][i] = dict(d, s=k); moved += 1
    json.dump(X, open(os.path.join(ROOT, f"{sport}-mix.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{sport}-mix.json: {moved} played Pinpoint/Stack days kept on their original lists")


for s in ("nba", "nfl", "nhl", "mlb"): finish(s) if A_.finish else merge(s)
