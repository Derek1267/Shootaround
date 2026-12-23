"""Knecht 4 puzzle generator with a uniqueness solver."""
import random, collections
from common import per_game, nickname
import wordplay, funcats

STATIC = {"college", "draft", "height", "name", "wordplay", "team", "award", "pos", "hof", "jersey"}  # facts that can't change for active players
WEIGHT = {"team": 0.0, "award": 1.0, "trophy": 1.2, "college": 1.5, "draft": 1.6, "height": 2.0,
          "milestone": 2.2, "loyal": 2.0, "name": 3.2, "pos": 0.4, "hof": 1.1, "travel": 2.3, "long": 2.0, "jersey": 2.1, "wordplay": 3.0}
HINT = {"team": "A franchise they all played for", "college": "Where they played before the NBA",
        "draft": "Draft night", "award": "End-of-season hardware", "trophy": "Trophy case",
        "milestone": "A big career number", "height": "Measure them", "loyal": "Never changed jerseys",
        "name": "Look at the names, not the players", "pos": "Where they lined up", "hof": "Springfield, Massachusetts",
        "travel": "Packed a lot of suitcases", "long": "They lasted", "jersey": "Look at the back of the jersey",
        "wordplay": "Look at the names, not the players"}
# Grid variety: at most one group of each type, and college and draft count as one kind ("where they came from")
KIND = {"college": "origin", "draft": "origin", "wordplay": "name", **funcats.KIND}   # word play and "First name X" count as one kind
STATIC |= funcats.STATIC; WEIGHT.update(funcats.WEIGHT); HINT.update(funcats.HINT)
NAME_COOL = 60          # one "First name Jalen" at most every 60 days (Derek: they came up too often)
WORD_COOL = 14

JERSEY_HINT = "Look at the back of the jersey"
JERSEY_TOP = 250        # only the best-known players can be a jersey-number answer
def star(p):
    """Well known enough that fans remember his number."""
    h = p.get("honors") or {}
    return bool(p.get("hof") or (h.get("probowl") or 0) >= 4 or (h.get("allstar") or p.get("allstar") or 0) >= 4
                or (h.get("allpro") or 0) >= 2 or (p.get("allnba") or 0) >= 2)

def jersey_cats(E, add, fame, exact=False):
    """'Wore No. 12' links. m = everyone who wore the number in any season (so the solver and the strict checks see every
    possible fit); pick = well-known players who wore it in most of their seasons; known = players whose number is on
    record for every season and never changed it, the only players a jersey grid may show."""
    # every season on record, all with the same number: season rosters (NFL, NHL, MLB) can miss a mid-season switch, so
    # players who changed numbers (Griffey's 24, 30 and 3) never go on a jersey board, not even in another group.
    # exact=True (NBA: Basketball-Reference lists every number by team and season) keeps players who changed numbers.
    known = {pid for pid, p in E.items() if p.get("jersey") and all("?" not in v for v in p["jersey"].values())
             and len(p["jersey"]) >= p["seasons"] and (exact or p.get("jersey_exact") or len({n for v in p["jersey"].values() for n in v}) == 1)}
    ranked = sorted(E, key=lambda pid: fame(E[pid]), reverse=True)
    top, elite = set(ranked[:JERSEY_TOP]), set(ranked[:JERSEY_TOP // 2])
    wore = collections.defaultdict(set); main = collections.defaultdict(set)
    for pid, p in E.items():
        for y, v in (p.get("jersey") or {}).items():
            for n in v:
                if n != "?": wore[n].add(pid)
        if pid in known and pid in top and (star(p) or pid in elite) and p["seasons"] >= 4:   # no rookies
            cnt = collections.Counter(n for v in p["jersey"].values() for n in v)
            for n, k in cnt.items():
                if k >= 0.6 * len(p["jersey"]): main[n].add(pid)
    for n, m in wore.items():
        if len(main[n]) >= 4:                     # a number needs at least four well-known wearers
            add("jersey:" + n, "jersey", f"Wore No. {n}", m, pick=main[n], known=known)


def build_catalog(P, fame=None):
    cats = []
    def add(cid, typ, label, members, pick=None, known=None, near=None, hint=None):
        cats.append({"id": cid, "type": typ, "label": label, "hint": hint or HINT[typ], "m": set(members)})
        if pick is not None: cats[-1].update(pick=set(pick), known=set(known), min=4, cool=45)
        elif known is not None: cats[-1]["known"] = set(known)
        if near is not None: cats[-1].update(near=set(near) | set(members), cool=WORD_COOL)
        if typ == "name": cats[-1]["cool"] = NAME_COOL
        if typ in funcats.COOL: cats[-1]["cool"] = max(cats[-1].get("cool", 0), funcats.COOL[typ])
    era = {pid: p for pid, p in P.items() if p["from"] >= 1980}
    retired = {pid for pid, p in era.items() if p["to"] <= 2025}

    teams = collections.defaultdict(set)
    for pid, p in era.items():
        for s in p["path"]:
            teams[nickname(s["full"])].add(pid)
    for t, m in teams.items():
        add("team:" + t, "team", f"Played for the {t}", m)

    cols = collections.defaultdict(set)
    for pid, p in era.items():
        for c in p["colleges"]:
            cols[c].add(pid)
    for c, m in cols.items():
        add("college:" + c, "college", f"Played college ball at {c}", m)

    add("draft:1", "draft", "No. 1 overall picks", [pid for pid, p in era.items() if p["draft"] and p["draft"]["pick"] == 1])
    add("draft:2", "draft", "No. 2 overall picks", [pid for pid, p in era.items() if p["draft"] and p["draft"]["pick"] == 2])
    add("draft:r2", "draft", "Second-round picks", [pid for pid, p in era.items() if p["draft"] and p["draft"]["year"] >= 1989 and p["draft"]["pick"] >= 31])
    add("draft:un", "draft", "Went undrafted", [pid for pid, p in era.items() if not p["draft"] and p["from"] >= 1990])

    names = {"mvp": "Won MVP", "dpoy": "Won Defensive Player of the Year", "roy": "Won Rookie of the Year",
             "smoy": "Won Sixth Man of the Year", "mip": "Won Most Improved Player"}
    for a, label in names.items():
        add("award:" + a, "award", label, [pid for pid, p in era.items() if any(x[0] == a for x in p["awards"])])
    add("trophy:as10", "trophy", "10 or more All-Star selections", [pid for pid, p in era.items() if p["allstar"] >= 10])
    add("trophy:rings3", "trophy", "Won 3 or more championships", [pid for pid in retired if era[pid]["rings"] >= 3])

    t = lambda pid, k: era[pid]["tot"].get(k, 0)
    for k, n, label in [("pts", 20000, "20,000+ career points"), ("trb", 10000, "10,000+ career rebounds"),
                        ("ast", 6000, "6,000+ career assists"), ("stl", 1500, "1,500+ career steals"),
                        ("blk", 1500, "1,500+ career blocks"), ("x3p", 2000, "2,000+ career three-pointers")]:
        add(f"milestone:{k}", "milestone", label, [pid for pid in era if t(pid, k) >= n])

    # more kinds of links, so grids aren't mostly teams, colleges and draft spots
    # no position groups: the data lists positions too loosely (John Collins is "F", Al Horford "C-F"), so "Centers" can't be fair
    add("hof", "hof", "Hall of Famers", [pid for pid, p in era.items() if p["hof"]])
    add("trophy:allnba5", "trophy", "5 or more All-NBA selections", [pid for pid, p in era.items() if p["allnba"] >= 5])
    add("trophy:alldef5", "trophy", "5 or more All-Defensive selections", [pid for pid, p in era.items() if p["alldef"] >= 5])
    add("travel:7", "travel", "Played for 7 or more franchises", [pid for pid, p in era.items() if len({nickname(s["full"]) for s in p["path"]}) >= 7])
    add("long:17", "long", "17 or more NBA seasons", [pid for pid in retired if era[pid]["seasons"] >= 17])
    add("long:1200", "long", "1,200+ games played", [pid for pid in retired if era[pid]["tot"].get("g", 0) >= 1200])
    add("height:7", "height", "Listed at 7 feet or taller", [pid for pid, p in era.items() if p["ht"] and p["ht"] >= 84])
    add("height:6", "height", "Listed at 6 feet or shorter", [pid for pid, p in era.items() if p["ht"] and p["ht"] <= 72])
    add("loyal", "loyal", "10+ seasons, all with one team", [pid for pid in retired if len(era[pid]["path"]) == 1 and era[pid]["seasons"] >= 10])

    first = collections.defaultdict(set); last = collections.defaultdict(set)
    for pid, p in era.items():
        parts = p["name"].replace(" Jr.", "").replace(" III", "").replace(" II", "").split()
        if len(parts) >= 2:
            first[parts[0]].add(pid); last[parts[-1]].add(pid)
    for n, m in first.items():
        add("first:" + n, "name", f"First name {n}", m)
    for n, m in last.items():
        add("last:" + n, "name", f"Last name {n}", m)
    wordplay.cats_for({pid: p["name"] for pid, p in era.items()}, add)
    if fame: jersey_cats(era, add, fame, exact=True)
    funcats.nba(add, list(era), P)
    return cats

def count_solutions(players, cats, limit=2):
    """players: list of 16 pids; cats: 4 category dicts. Count ways to split into 4 groups of 4, one per category."""
    options = [[i for i, c in enumerate(cats) if p in c["m"]] for p in players]
    if any(not o for o in options): return 0
    order = sorted(range(16), key=lambda i: len(options[i]))
    cap = [4, 4, 4, 4]; found = 0
    def rec(k):
        nonlocal found
        if found >= limit: return
        if k == 16: found += 1; return
        for c in options[order[k]]:
            if cap[c]:
                cap[c] -= 1; rec(k + 1); cap[c] += 1
    rec(0)
    return found

def generate(P, fame, day_levels, days, cats=None, era=None, active_to=2026, static=None, weight=None, type_w=None, seed=4444, sizes=(320, 520, 760),
             avoid_groups=(), prior_use=None):
    """avoid_groups / prior_use: groups and player use counts from puzzles already published, when adding more days."""
    """NBA defaults; other sports pass their own catalog (cats), eligible player ids (era) and settings."""
    rng = random.Random(seed)
    STATIC_ = static or STATIC
    WEIGHT_ = weight or WEIGHT
    if cats is None:
        cats = build_catalog(P, fame)
    if era is None:
        dup = {n for n, k in collections.Counter(p["name"] for p in P.values() if p["from"] >= 1980).items() if k > 1}
        era = [pid for pid, p in P.items() if p["from"] >= 1980 and per_game(p)["g"] >= 200 and p["name"] not in dup]
    era = sorted(era, key=lambda pid: fame(P[pid]), reverse=True)
    rank = {pid: i for i, pid in enumerate(era)}
    universe = [set(era[:sizes[0]]), set(era[:sizes[1]]), set(era[:sizes[2]])]
    active = {pid for pid in era if P[pid]["to"] >= active_to}

    pcats = collections.defaultdict(list)                 # player -> indexes of the links they fit
    for ci, c in enumerate(cats):
        for pid in c["m"]: pcats[pid].append(ci)
    use_p = collections.Counter(prior_use or {}); use_c = collections.Counter(); last_c = {}; past = collections.defaultdict(list)
    seen_groups = set(avoid_groups)
    out, tries_total, herr_total = [], 0, 0

    cap = [10]
    def eligible(c, U):
        pool = c.get("pick", c["m"]) & U          # "pick": the players who may be shown for this link (e.g. jersey numbers: well-known wearers only)
        if c["type"] not in STATIC_:
            pool -= active
        return [pid for pid in pool if use_p[pid] < cap[0]]

    TYPE_W = type_w or {"team": 1.6, "college": 0.9, "draft": 0.8, "award": 1.5, "name": 0.45, "milestone": 1.3,
              "trophy": 1.3, "height": 0.9, "loyal": 0.6, "pos": 0.9, "hof": 1.0, "travel": 1.1, "long": 0.9, "jersey": 1.5, "wordplay": 1.2,
              **funcats.TYPE_W}
    for d in range(days):
        lvl = day_levels[d]; U = universe[lvl]
        def make_usable(cool):
            u = collections.defaultdict(list)
            for c in cats:
                if d - last_c.get(c["id"], -99) >= max(cool, c.get("cool", 0)) and len(eligible(c, U)) >= c.get("min", 6):
                    u[c["type"]].append(c)
            return u
        cap[0] = 10
        usable = make_usable(10)
        tries_day = 0; why = collections.Counter()
        while True:
            tries_total += 1; tries_day += 1
            relax = tries_day > 1500
            if tries_day == 5000:   # escalate 1: shorter cooldown
                cap[0] = 12; usable = make_usable(3)
            if tries_day == 12000:  # escalate 2: borrow the next level's bigger player pool
                U = universe[min(lvl + 1, 2)] if U is not universe[2] else set(era); usable = make_usable(3)
            if tries_day == 25000:
                print("stuck day", d, dict(why), flush=True)
                cap[0] = 99; usable = make_usable(0)
            pick, types, kinds = [], collections.Counter(), collections.Counter()
            tlist = [t for t in TYPE_W if usable[t]]
            kind_cap = 1 if tries_day < 25000 else 2           # last-resort escape only: allow a repeat kind
            if len(tlist) < 3:   # this level's player pool is used up: borrow from the next level
                if len(U) < len(universe[2]): U = universe[min(lvl + 1, 2)]
                else: U = set(era); cap[0] = max(cap[0] + 2, 14)
                usable = make_usable(0); continue
            fresh = [x for x in tlist if x in funcats.HINT]
            for step in range(12):
                # Derek (Dec 22): grids felt samey, so most attempts open with one of the newer, more creative links
                if step == 0 and fresh and tries_day < 4000 and rng.random() < 0.85:
                    t = rng.choices(fresh, weights=[TYPE_W[x] for x in fresh])[0]
                else:
                    t = rng.choices(tlist, weights=[TYPE_W[x] for x in tlist])[0]
                k = KIND.get(t, t)
                if kinds[k] >= (1 if k == "team" else kind_cap): continue   # never two team links (or rivalry / won-with links) in one grid
                opts = [c for c in usable[t] if c not in pick]
                if not opts: continue
                low = min(use_c[c["id"]] for c in opts)
                c = rng.choice([c for c in opts if use_c[c["id"]] <= low + 1])
                pick.append(c); types[t] += 1; kinds[k] += 1
                if len(pick) == 4: break
            if len(pick) < 4: why["pick"] += 1; continue
            chosen, ok = [], True
            taken = set(); other = collections.Counter(); pick_ids = {id(c) for c in pick}
            need = [c2["known"] for c2 in pick if "known" in c2]          # a jersey link: everyone on the board needs their numbers on record
            for c in pick:
                # only players who fit this link and none of the other three, so every link fits exactly its own four
                el = [pid for pid in eligible(c, U) if pid not in taken and not any(pid in c2.get("near", c2["m"]) for c2 in pick if c2 is not c)
                      and all(pid in kn for kn in need)]
                w = {pid: 1.0 / (1 + use_p[pid] * 1.5) * (1.0 / (1 + rank[pid] / 150)) for pid in el}
                grp = []
                while len(grp) < 4 and el:
                    pid = rng.choices(el, weights=[w[x] for x in el])[0]
                    el.remove(pid)
                    # skip anyone who would give some other link a fourth player on the board
                    if any(other[ci] >= 3 for ci in pcats.get(pid, ()) if id(cats[ci]) not in pick_ids): continue
                    grp.append(pid)
                    for ci in pcats.get(pid, ()): other[ci] += 1
                if len(grp) < 4: ok = False; break
                chosen.append(sorted(grp)); taken |= set(grp)
            if not ok: why["members"] += 1; continue
            flat = [pid for g in chosen for pid in g]
            if any(frozenset(g) in seen_groups for g in chosen): continue
            # small links (jersey numbers): a new group shares at most two players with an earlier one, so the same faces don't keep coming back
            if any(len(set(g) & prev) > 2 for c, g in zip(pick, chosen) if "pick" in c for prev in past.get(c["id"], ())): why["again"] += 1; continue
            if count_solutions(flat, pick) != 1: why["unique"] += 1; continue
            # no accidental fifth group: no other category may hold 5+ of the 16
            fs = set(flat)
            # strict: every group's link fits exactly its four players and nobody else on the board (no decoys),
            # and no other link covers four or more of the sixteen (no look-alike fifth group)
            if any(len(c["m"] & fs) != 4 for c in pick): why["strict"] += 1; continue
            # word play: nobody else on the board who could be argued in (Lambert for "animal", a Y for "one vowel")
            if any(len(c.get("near", c["m"]) & fs) != 4 for c in pick): why["near"] += 1; continue
            # a jersey-number link needs every number every player on the board wore, so nobody else could have worn it
            if any("known" in c and not fs <= c["known"] for c in pick): why["known"] += 1; continue
            if any(len(c["m"] & fs) >= 4 for c in cats if c not in pick): why["fifth"] += 1; continue
            herrings = 0
            break
        herr_total += herrings
        if d % 20 == 0 or tries_day > 2000: print("day", d, "lvl", lvl, "tries", tries_day, flush=True)
        order = sorted(range(4), key=lambda i: WEIGHT_.get(pick[i]["type"], 1.5) + rng.random() * 0.8)
        groups = []
        for tier, i in enumerate(order):
            c = pick[i]
            groups.append({"tier": tier, "type": c["type"], "label": c["label"], "hint": c["hint"],
                           "p": sorted((P[pid]["name"] for pid in chosen[i]), key=lambda n: n.split()[-1])})
            use_c[c["id"]] += 1; last_c[c["id"]] = d; past[c["id"]].append(set(chosen[i]))
            seen_groups.add(frozenset(chosen[i]))
            for pid in chosen[i]: use_p[pid] += 1
        out.append({"lvl": lvl, "groups": groups})
    report = (f"k4: {len(out)} puzzles, {len(out)*4} groups, attempts {tries_total}, avg decoys {herr_total/len(out):.2f}, "
              f"distinct categories used {len(use_c)}, distinct players {len(use_p)}, max player uses {max(use_p.values())}")
    return out, report
