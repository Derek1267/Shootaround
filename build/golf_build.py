"""Golf: one hole a day. A career list (points, home runs, sacks…) and a target:
  rank hole   "Who is #50 on the career points list?"
  value hole  "Who's closest to 20,000 career points?"
The kind of hole is picked at random each day (seeded, so it never changes once published).

Writes into the puzzle files (<set>.json):
  golfLists    {stat: {l: label, u: unit, n: [names…], v: [values…]}}  top LIST_N players for each stat, best first
  golf         one hole per day, same length as the other games, difficulty from the shared weekday schedule
  practice.golf  one medium hole that never matches a daily one

NBA, NHL and MLB lists are the real all-time lists: every player in the data (NBA from 1949–50, NHL from 1917–18,
MLB from 1871), so "#2 in career games" is Robert Parish whichever era is picked. The era only decides who can be
the answer (All-time: played a season since 1980, or 1975 for MLB; Modern: career midpoint 2010 or later), and the
list marks those players (p) so Stack can pick from them too.
NFL (draft picks since 1980) and soccer (league games since 2012–13) can't make true all-time lists from this data,
so their lists say what they cover and they only get number holes ("closest to"), never "who is #N".
NBA holes stay clear of anyone whose first season in the data is 1949–50, as their BAA seasons (1946–49) are missing.

  SHOOTAROUND_RAW=... python3 golf_build.py nba|nfl|nhl|mlb|soccer [--era modern] [--keep N]
--keep N leaves the first N days exactly as they are (for re-runs after days have been published).
"""
import os, sys, json, math, random, collections, argparse
import build_sport as S
from common import load as load_nba, nickname

ap = argparse.ArgumentParser(); ap.add_argument("sport"); ap.add_argument("--era", default="all"); ap.add_argument("--keep", type=int, default=0)
A = ap.parse_args()
SPORT, ERA = A.sport, ("all" if A.sport == "soccer" else A.era)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "sets")
FILE = os.path.join(ROOT, f"{SPORT}.json" if ERA == "all" else f"{SPORT}-{ERA}.json")
RETIRED = json.load(open(os.path.join(HERE, "retired.json"), encoding="utf-8"))
LIST_N = 400
PAR, STROKES = 4, 6

# ---------- players ----------
NBA_POS = {"PG": "Point guard", "SG": "Shooting guard", "SF": "Small forward", "PF": "Power forward", "G": "Guard", "F": "Forward", "C": "Center"}
def nba_season(y): return f"{y-1}–{str(y)[2:]}"
if SPORT == "nba":
    P = load_nba()
    for p in P.values():
        p["stats"] = {k: int(v) for k, v in p["tot"].items() if k in ("pts", "trb", "ast", "stl", "blk", "x3p", "g", "mp", "ft")}
        p["pos_l"] = " / ".join([NBA_POS.get(x, x) for x in p["pos"].split("-") if x and x != "NA"][:1]) or "—"
    CFG = {"league": "NBA", "season": nba_season, "active_to": 2026, "era_from": 1980}
    SINCE = "since 1980"
else:
    CFG = S.CFG[SPORT]; P = CFG["load"]()
    for p in P.values(): p["pos_l"] = p.get("pos") or "—"
    if SPORT == "nfl":
        for p in P.values():
            t = p["tot"]; p["stats"] = {k: int(t.get(src) or 0) for k, src in [("pyd", "pass_yards"), ("ptd", "pass_tds"), ("ryd", "rush_yards"), ("rtd", "rush_tds"),
                                        ("rec", "receptions"), ("recyd", "rec_yards"), ("rectd", "rec_tds"), ("sk", "def_sacks"), ("int", "def_ints"), ("tkl", "def_solo_tackles"), ("cmp", "pass_completions")]}
    if SPORT == "nhl":
        for p in P.values():
            if p.get("stats"): p["stats"]["sog"] = int((p.get("tot") or {}).get("shots") or 0)
    if SPORT == "mlb":
        for p in P.values():
            if p.get("stats"):
                b, pt = (p.get("tot") or {}).get("bat") or {}, (p.get("tot") or {}).get("pit") or {}
                p["stats"].update(dbl=int(b.get("X2B") or 0), tpl=int(b.get("X3B") or 0), sho=int(pt.get("SHO") or 0))
    SINCE = {"nfl": "draft picks since 1980", "nhl": "since 1980", "mlb": "since 1975", "soccer": "since 2012–13"}[SPORT]

def in_pool(p):
    if ERA == "modern": return (p["from"] + p["to"]) / 2 >= S.MODERN_FROM
    return p["to"] >= CFG["era_from"]
POOL = [p for p in P.values() if in_pool(p) and p.get("stats")]
# era "mix" (the one set the site uses): the all-time pool, with answers from modern players 85% of the time
MODERN_IDS = {p["id"] for p in POOL if (p["from"] + p["to"]) / 2 >= S.MODERN_FROM} if ERA == "mix" else None
POOL_IDS = {p["id"] for p in POOL}
FULL = SPORT in ("nba", "nhl", "mlb")                          # these lists are the real all-time lists
LISTED = [p for p in P.values() if p.get("stats") and p.get("from")] if FULL else POOL
if FULL: POOL_LABEL = "All-time list · the answer played in the 2010s or 2020s" if ERA == "modern" else "All-time list"
else: POOL_LABEL = "Modern-era players" if ERA == "modern" else f"Players {SINCE}"

# names: a name two listed players share gets their years, so every guess is one exact player
cnt = collections.Counter(p["name"] for p in LISTED)
def shown(p): return p["name"] if cnt[p["name"]] == 1 else f"{p['name']} ({p['from']}–{p['to']})"

def span(p):
    a = CFG["season"](p["from"])
    if p["to"] >= CFG["active_to"]:
        end = RETIRED.get(SPORT, {}).get(p["name"])
        if end is None: return f"{a} to now"
        return end if end == a else f"{a} to {end}"
    b = CFG["season"](p["to"])
    return a if a == b else f"{a} to {b}"

# ---------- the lists ----------
STATS = {
    "nba": [("pts", "points", "Career points", 4), ("trb", "rebounds", "Career rebounds", 3), ("ast", "assists", "Career assists", 3),
            ("x3p", "3-pointers", "Career 3-pointers made", 2), ("stl", "steals", "Career steals", 1), ("blk", "blocks", "Career blocks", 1),
            ("g", "games", "Career games played", 1), ("mp", "minutes", "Career minutes played", 1), ("ft", "free throws", "Career free throws made", 1)],
    "nfl": [("pyd", "passing yards", "Career passing yards", 3), ("ptd", "passing TDs", "Career passing touchdowns", 2), ("ryd", "rushing yards", "Career rushing yards", 3),
            ("rtd", "rushing TDs", "Career rushing touchdowns", 1), ("rec", "catches", "Career receptions", 2), ("recyd", "receiving yards", "Career receiving yards", 3),
            ("rectd", "receiving TDs", "Career receiving touchdowns", 1), ("sk", "sacks", "Career sacks", 2), ("int", "interceptions", "Career interceptions", 1),
            ("tkl", "solo tackles", "Career solo tackles", 1), ("cmp", "completions", "Career pass completions", 1)],
    "nhl": [("p", "points", "Career points", 4), ("g", "goals", "Career goals", 4), ("a", "assists", "Career assists", 3), ("gp", "games", "Career games played", 1),
            ("ppg", "power-play goals", "Career power-play goals", 1), ("gwg", "game-winning goals", "Career game-winning goals", 1), ("pim", "penalty minutes", "Career penalty minutes", 1),
            ("shg", "short-handed goals", "Career short-handed goals", 1), ("pm", "plus-minus", "Career plus-minus", 1), ("sog", "shots", "Career shots on goal", 1)],
    "mlb": [("hr", "home runs", "Career home runs", 4), ("h", "hits", "Career hits", 3), ("rbi", "RBIs", "Career RBIs", 2), ("r", "runs", "Career runs scored", 1),
            ("sb", "stolen bases", "Career stolen bases", 1), ("w", "wins", "Career pitching wins", 2), ("so", "strikeouts", "Career strikeouts (pitching)", 2), ("sv", "saves", "Career saves", 1),
            ("dbl", "doubles", "Career doubles", 1), ("tpl", "triples", "Career triples", 1), ("sho", "shutouts", "Career shutouts (pitching)", 1), ("cg", "complete games", "Career complete games", 1)],
    "soccer": [("gl", "goals", "League goals since 2012–13", 4), ("ast", "assists", "League assists since 2012–13", 3), ("g", "games", "League games since 2012–13", 1),
               ("caps", "caps", "International caps", 2), ("ig", "goals", "International goals", 2), ("min", "minutes", "League minutes since 2012–13", 1)],
}[SPORT]
LISTS, RANKED = {}, {}
for key, unit, label, _ in STATS:
    rows = sorted(((int(p["stats"].get(key) or 0), p) for p in LISTED if (p["stats"].get(key) or 0) > 0), key=lambda x: (-x[0], x[1]["name"]))[:LIST_N]
    LISTS[key] = {"l": label, "u": unit, "n": [shown(p) for _, p in rows], "v": [v for v, _ in rows],
                  "p": [1 if p["id"] in POOL_IDS else 0 for _, p in rows]}
    if MODERN_IDS is not None: LISTS[key]["m"] = [1 if p["id"] in MODERN_IDS else 0 for _, p in rows]   # mix: modern players, for Stack
    RANKED[key] = rows
def rank_of(key, i):            # competition ranking: ties share a rank (1, 2, 2, 4)
    v = RANKED[key][i][0]; return 1 + sum(1 for x, _ in RANKED[key] if x > v)

# ---------- clues: never the answer's own number on a value hole ----------
def team_most(p):
    if SPORT == "soccer":                       # soccer stints carry no years: the club his senior career started at
        first = next((s["t"] for s in p["path"] if not s.get("loan")), None)
        return first or "—"
    yrs = collections.Counter()
    for s in p["path"]:
        t = nickname(s["full"]) if "full" in s else s["t"]
        yrs[t] += s["to"] - s["from"] + 1
    return yrs.most_common(1)[0][0] if yrs else "—"
def origin(p):
    d = p.get("draft")
    if SPORT == "soccer": return ("Nationality", p.get("nat") or "—")
    if d and d.get("pick"):
        tm = d.get("team"); tm = nickname(tm) if SPORT == "nba" and tm else tm
        return ("Drafted", f"{d['year']} · pick {d['pick']}" + (f" ({tm})" if tm else ""))
    b = p.get("birth") or {}
    if b.get("country"): return ("Born in", b["country"].replace("the USA", "the USA"))
    return ("Drafted", "Undrafted" if SPORT in ("nba", "nfl") else "—")
def initials(n): return " ".join(w[0] + "." for w in n.split() if w[0].isalpha())
def clues(p, key, kind, rank, value, unit):
    nt = len({(s.get("full") or s.get("t")) for s in p["path"]})
    out = [("Position", p["pos_l"]), ("Career", span(p)), ("Started at" if SPORT == "soccer" else "Played most for", team_most(p)), origin(p)]
    out.append(("All-time rank" if FULL else "Rank on this list", f"#{rank}") if kind == "value" else (f"His total", f"{value:,} {unit}"))
    out.append(("Initials", initials(p["name"])))
    if out[2][1] == "—": out[2] = ("Teams played for", f"{nt} team{'s' if nt != 1 else ''}")
    return [{"l": l, "v": v} for l, v in out]

# ---------- holes ----------
D = json.load(open(FILE, encoding="utf-8"))
levels = [z["lvl"] for z in D["knecht"]]
N = len(levels)
RANGE = {0: (2, 20), 1: (12, 60), 2: (35, 150)} if SPORT != "soccer" else {0: (2, 40), 1: (12, 90), 2: (35, 180)}   # soccer totals tie often, so it needs a wider band
def nice(v):                    # a round target near v: 23,456 -> 23,500; 1,234 -> 1,200; 456 -> 460; 78 -> 78
    digits = len(str(int(v)))
    step = 1 if digits <= 2 else 10 ** (digits - 2) // (2 if digits >= 5 else 1)
    return max(step, int(round(v / step) * step)), step
weights = [w for *_, w in STATS]

def make_hole(rng, lvl, recent, used, avoid=(), modern=True):
    for tries in range(20000):
        relax = tries > 6000                    # rare: let a stat repeat or a player return sooner rather than give up
        key, unit, label, _ = rng.choices(STATS, weights=weights)[0]
        if key in recent[-2:] and not relax: continue
        rows = RANKED[key]
        want = POOL_IDS
        if MODERN_IDS is not None:                                   # mix: pick the kind of player first, 85 / 15
            want = MODERN_IDS if (modern or relax) else POOL_IDS - MODERN_IDS    # chosen once per day (see below)
        mine = [j for j, (_, q) in enumerate(rows) if q["id"] in want]   # difficulty counts that group's own players: easy = its top 20
        lo, hi = RANGE[lvl]
        if hi > len(mine) - 5: hi = len(mine) - 5; lo = min(lo, max(2, hi // 2))      # short lists (modern MLB hits): stay inside them
        if hi <= lo: continue
        kind = rng.choice(["rank", "value"]) if FULL else "value"
        i = mine[rng.randint(lo, hi) - 1]
        if kind == "rank":
            v = rows[i][0]
            if sum(1 for x, _ in rows if x == v) > 1: continue              # a tied spot has no single answer
            target, ans_i = rank_of(key, i), i
        else:
            target, step = nice(rows[i][0])
            dist = sorted(((abs(x - target), j) for j, (x, _) in enumerate(rows)))
            if dist[0][0] == dist[1][0] or dist[0][0] > step: continue      # one clear closest player
            ans_i = dist[0][1]
        p = rows[ans_i][1]
        if p["id"] not in want: continue                         # the answer is always from the picked era
        if SPORT == "nba":                                           # stay clear of players missing their BAA seasons
            edge = [j for j, (_, q) in enumerate(rows) if q.get("from", 9999) <= 1950]
            if kind == "rank" and any(j <= ans_i + 20 for j in edge): continue
            if kind == "value" and any(abs(rows[j][0] - target) <= 3 * step for j in edge): continue
        # the same player and list at most once every 180 days, and the same player at most once every 60 (relaxed if stuck)
        gap_list, gap_player = (60, 21) if SPORT == "soccer" else (180, 60)      # soccer has three lists and many tied totals
        if relax: gap_list //= 2                                     # short lists (modern MLB) need the player-and-list gap halved
        if any(u[0] == p["id"] and u[1] == key and u[3] > len(used) - gap_list for u in used): continue
        if not relax and any(u[2] == p["name"] and u[3] > len(used) - gap_player for u in used): continue
        if target in (1,) or (key, kind, target) in avoid: continue
        value = rows[ans_i][0]; rank = rank_of(key, ans_i)
        return {"lvl": lvl, "k": kind, "s": key, "t": target, "a": shown(p), "av": value, "ar": rank,
                "c": clues(p, key, kind, rank, value, unit)}, (p["id"], key, p["name"], len(used))
    raise SystemExit(f"could not place a hole (level {lvl}, {len(used)} placed)")

rng = random.Random(f"golf:{os.path.basename(FILE)}")
old = D.get("golf", [])[:A.keep]
holes, recent, used = list(old), [h["s"] for h in old], []
for h in old:
    j = LISTS[h["s"]]["n"].index(h["a"]); used.append((RANKED[h["s"]][j][1]["id"], h["s"], RANKED[h["s"]][j][1]["name"], len(used)))
for i in range(len(old), N):
    h, u = make_hole(rng, levels[i], recent, used, modern=rng.random() < .85); holes.append(h); recent.append(h["s"]); used.append(u)
daily_keys = {(h["s"], h["k"], h["t"]) for h in holes}
pr = None
for lvl in (1, 2, 0):                        # practice: never a daily hole; medium if it can be, else hard, else easy
    try: pr, _ = make_hole(random.Random(f"golf-practice:{os.path.basename(FILE)}:{lvl}"), lvl, [], [], daily_keys); break
    except SystemExit: pass
if pr is None: raise SystemExit("no practice hole that differs from every daily one")

D["golfLists"] = {"pool": POOL_LABEL, "full": FULL, "par": PAR, "strokes": STROKES, "lists": LISTS}
D["golf"] = holes
D.setdefault("practice", {})["golf"] = pr
json.dump(D, open(FILE, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
kinds = collections.Counter(h["k"] for h in holes); stats = collections.Counter(h["s"] for h in holes)
print(f"{os.path.basename(FILE)}: {len(holes)} holes ({dict(kinds)}), stats {dict(stats)}, pool {len(POOL)} players, list sizes {[len(l['n']) for l in LISTS.values()]}")
