"""More names to guess (Derek, Dec 21 2026: "players can't type in a lot of players").

The puzzles only ever use the main pool, but any real player from the era can be typed as a guess, so a name that
won't come up in the list really is wrong. Writes sets/<sport>-mix.more.json (soccer: sets/soccer.more.json) (split.py copies it to data/) = {"players": [...]}, same entries as the
set's "players" (name, teams, career numbers), for everyone not already in the set. The page loads it beside the core.

    python3 more_players.py nba nfl nhl mlb soccer
"""
import os, sys, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data"); SETS = os.path.join(HERE, "sets")

def write(sport, out):
    key = "soccer" if sport == "soccer" else f"{sport}-mix"       # the set the site loads for this sport
    have = {p["n"] for p in json.load(open(os.path.join(SETS, f"{key}.json"), encoding="utf-8"))["players"]}
    out = [p for p in out if p["n"] not in have]
    path = os.path.join(SETS, f"{key}.more.json")   # split.py copies it to data/
    json.dump({"players": out}, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{sport}: {len(have)} in the set, {len(out)} more to guess, {os.path.getsize(path) // 1024} KB")

for sport in sys.argv[1:] or ["nba", "nfl", "nhl", "mlb", "soccer"]:
    if sport == "nba":
        from common import load, per_game, nickname
        P = load()
        cand = [p for p in P.values() if p["from"] >= 1970 and per_game(p)["g"] >= 20]
        dup = {n for n, k in collections.Counter(p["name"] for p in P.values() if p["from"] >= 1965).items() if k > 1}
        out = []
        for p in sorted(cand, key=lambda p: p["name"]):
            if p["name"] in dup: continue
            pg = per_game(p)
            out.append({"n": p["name"], "a": p["to"] >= 2026, "t": list(dict.fromkeys(nickname(s["full"]) for s in p["path"])),
                        "s": {k: pg[k] for k in ["g", "ppg", "rpg", "apg", "fg", "x3", "ft", "spg", "bpg", "tov"]}})
        write(sport, out)
    else:
        import build_sport as B
        cfg = B.CFG[sport]; P = cfg["load"]()
        dup = {n for n, k in collections.Counter(p["name"] for p in P.values() if p["from"] >= cfg["era_from"] - 10).items() if k > 1}
        g = lambda p: (p["stats"] or {}).get("gp" if sport == "nhl" else "g") or 0
        cand = [p for p in P.values() if p["from"] >= cfg["era_from"] - 5 and p["name"] not in dup and p["stats"] is not None and p["role"] and g(p) >= 10]
        out = [{"n": p["name"], "r": p["role"], "t": list(dict.fromkeys(s["t"] for s in p["path"])), "s": p["stats"]} for p in sorted(cand, key=lambda p: p["name"])]
        write(sport, out)
