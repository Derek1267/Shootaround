"""More creative Quads links (Derek, Dec 22 2026: "so far it's been about the same groups").

Each sport gets links from three sources:
  - computed from the season-by-season data: league leaders, huge single seasons, titles won alongside a star,
    players who crossed a famous rivalry, draft-night trades;
  - hand-made lists of well-known facts (Finals MVPs, dunk contest winners, signature shoes, Heisman winners...);
  - families: brothers or fathers in the same league.

Fairness: every hand-made list has a "near" set of players a fan could argue fit, which the generator keeps off any
board that uses the link. For families, "near" is everyone who shares a last name with another player in the league's
whole history, so an unlisted brother can never sit on the board. For lists that end before the latest season we
could not check, the players active in that season are "near" too. Names that don't match a player are printed, so
typos show up when the catalog is built.
"""
import os, csv, re, collections, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("SHOOTAROUND_RAW", os.path.join(HERE, "..", "raw-data"))
VERBOSE = os.environ.get("FUNCATS_VERBOSE") == "1"

HINT = {"title": "Top of the league that year", "season": "One monster season", "contest": "All-Star Saturday night",
        "family": "It runs in the family", "with": "Look who they won it with", "rival": "Crossed enemy lines",
        "coach": "Life after playing", "shoe": "Check their sneakers", "prep": "Skipped a step", "honor": "A big trophy",
        "birthx": "Where they were born", "dday": "Draft night"}
WEIGHT = {"title": 1.4, "season": 1.8, "contest": 1.5, "family": 2.2, "with": 2.0, "rival": 1.7, "coach": 2.0, "shoe": 1.3,
          "prep": 1.6, "honor": 1.0, "birthx": 1.4, "dday": 2.1}
TYPE_W = {"title": 1.7, "season": 1.6, "contest": 1.5, "family": 1.6, "with": 1.4, "rival": 1.3, "coach": 1.1, "shoe": 1.3,
          "prep": 1.0, "honor": 2.0, "birthx": 1.3, "dday": 0.9,
          "team": 1.1, "name": 0.3}       # Derek, Dec 22: more variety, so fewer plain team groups
# days before the same link may come back (the old default is 10): single links that would otherwise show up every few days
COOL = {"dday": 28, "honor": 18, "contest": 18, "family": 18, "shoe": 25, "prep": 25, "coach": 25, "with": 21, "rival": 21,
        "title": 14, "season": 14, "birthx": 14}
STATIC = {"title", "season", "contest", "family", "with", "rival", "coach", "shoe", "prep", "honor", "birthx", "dday"}   # a title or big season, once earned, stays
KIND = {"rival": "team", "with": "team", "dday": "origin", "prep": "origin"}   # never two team-like links in one grid

def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
SUFFIX = re.compile(r"\s+(Jr\.?|Sr\.?|II|III|IV|V)$", re.I)
def surname(n):
    return plain(SUFFIX.sub("", n)).split()[-1].lower() if n.strip() else ""

def name_index(P):
    idx = collections.defaultdict(set)
    for pid, p in P.items(): idx[plain(p["name"]).lower()].add(pid)
    return idx

def by_names(P, names, tag, idx=None):
    idx = idx or name_index(P)
    out, miss = set(), []
    for n in names:
        hit = idx.get(plain(n).lower())
        if hit: out |= hit
        else: miss.append(n)
    if miss and VERBOSE: print(f"  [{tag}] not in the data: {', '.join(miss)}")
    return out

def same_surname(P_all):
    """everyone who shares a last name with another player in the league's history: possible relatives"""
    by = collections.defaultdict(set)
    for pid, p in P_all.items(): by[surname(p["name"])].add(pid)
    return {pid for s in by.values() if len(s) > 1 for pid in s}

def family_links(add, P, P_all, brothers, fathers, league):
    near = same_surname(P_all)
    b = by_names(P, brothers, "brothers"); f = by_names(P, fathers, "fathers")
    add("fam:bro", "family", f"Has a brother who also played in the {league}", b, near=near | b)
    add("fam:dad", "family", f"His dad also played in the {league}", f, near=near | f)

def team_at(path, y, key):
    """the team a player finished season y with"""
    s = [st[key] for st in path if st["from"] <= y <= st["to"]]
    return s[-1] if s else None

def with_star(add, P, champs, key, stars, cup):
    """'Won a title alongside X': same champion team, same season. X himself is kept off the board."""
    idx = name_index(P)
    for star in stars:
        sp = idx.get(plain(star).lower())
        if not sp: continue
        sp = next(iter(sp)); sy = {y for y in champs if team_at(P[sp]["path"], y, key) == champs[y]}
        m = {pid for pid, p in P.items() if pid != sp and any(team_at(p["path"], y, key) == champs[y] for y in sy if p["from"] <= y <= p["to"])}
        add("with:" + star, "with", f"Won {cup} alongside {star}", m, near=m | {sp})

def rivals(add, P, pairs, key="t"):
    for a, b, label in pairs:
        m = {pid for pid, p in P.items() if {a, b} <= {s[key] for s in p["path"]}}
        add(f"rival:{a}-{b}", "rival", label, m)

def known_links(add, P, groups, known, typ="birthx"):
    """links that need a fact we only know for some players (birthplace): every board player must be in known"""
    for cid, label, m in groups:
        add(cid, typ, label, m, known=known)

# ================================================================== NBA
NBA_FMVP = ["Magic Johnson", "Cedric Maxwell", "Moses Malone", "Larry Bird", "Kareem Abdul-Jabbar", "James Worthy", "Joe Dumars",
    "Isiah Thomas", "Michael Jordan", "Hakeem Olajuwon", "Tim Duncan", "Shaquille O'Neal", "Chauncey Billups", "Dwyane Wade",
    "Tony Parker", "Paul Pierce", "Kobe Bryant", "Dirk Nowitzki", "LeBron James", "Kawhi Leonard", "Andre Iguodala", "Kevin Durant",
    "Giannis Antetokounmpo", "Stephen Curry", "Nikola Jokić", "Jaylen Brown", "Shai Gilgeous-Alexander", "Jalen Brunson"]
NBA_DUNK = ["Larry Nance", "Dominique Wilkins", "Spud Webb", "Michael Jordan", "Kenny Walker", "Dee Brown", "Cedric Ceballos", "Harold Miner",
    "Isaiah Rider", "Brent Barry", "Kobe Bryant", "Vince Carter", "Desmond Mason", "Jason Richardson", "Fred Jones", "Josh Smith",
    "Nate Robinson", "Gerald Green", "Dwight Howard", "Blake Griffin", "Jeremy Evans", "Terrence Ross", "Zach LaVine",
    "Glenn Robinson III", "Donovan Mitchell", "Hamidou Diallo", "Derrick Jones Jr.", "Anfernee Simons", "Obi Toppin", "Mac McClung",
    "Keshad Johnson"]
NBA_DUNK_NEAR = ["John Wall", "Paul George", "Damian Lillard"]   # 2014 team format ("dunker of the night" Wall)
NBA_3PT = ["Larry Bird", "Dale Ellis", "Craig Hodges", "Mark Price", "Glen Rice", "Tim Legler", "Steve Kerr", "Jeff Hornacek", "Ray Allen",
    "Peja Stojaković", "Voshon Lenard", "Quentin Richardson", "Dirk Nowitzki", "Jason Kapono", "Daequan Cook", "Paul Pierce", "James Jones",
    "Kevin Love", "Kyrie Irving", "Marco Belinelli", "Stephen Curry", "Klay Thompson", "Eric Gordon", "Devin Booker", "Joe Harris",
    "Buddy Hield", "Karl-Anthony Towns", "Damian Lillard", "Tyler Herro"]
NBA_COACH = ["Doc Rivers", "Steve Kerr", "Jason Kidd", "Steve Nash", "Derek Fisher", "Tyronn Lue", "Monty Williams", "Byron Scott",
    "Avery Johnson", "Mark Jackson", "Kevin McHale", "Larry Bird", "Isiah Thomas", "Chauncey Billups", "Darvin Ham", "Willie Green",
    "Mike D'Antoni", "Rick Carlisle", "Terry Porter", "Sam Mitchell", "Nate McMillan", "Maurice Cheeks", "Paul Westphal", "Danny Ainge",
    "Kurt Rambis", "Vinny Del Negro", "Ime Udoka", "Lionel Hollins", "Johnny Davis", "Bill Cartwright", "Scott Skiles", "Larry Drew",
    "Jeff Hornacek", "Fred Hoiberg", "Luke Walton", "Brian Shaw", "Jacque Vaughn", "Michael Curry", "Dave Cowens", "Randy Wittman",
    "Don Chaney", "M.L. Carr", "Wes Unseld", "Jim Cleamons", "Mike Dunleavy", "John Lucas", "Mike Woodson", "Phil Jackson",
    "Doug Collins", "Paul Silas", "Eddie Jordan", "Earl Watson", "Sidney Lowe", "Keith Smart", "Reggie Theus", "Marc Iavaroni", "Jerry Sloan"]
# interim-only coaches, WNBA or college head coaches, long-time assistants: a fan could argue them in, so never on these boards
NBA_COACH_NEAR = ["Lindsey Hunter", "Kiki Vandeweghe", "Herb Williams", "Dennis Johnson", "Tony Brown", "Bob Lanier", "Juwan Howard",
    "Patrick Ewing", "Jerry Stackhouse", "Mark Price", "Kenny Smith", "Kevin Ollie", "Bill Laimbeer", "Michael Cooper", "Rick Mahorn",
    "Sam Cassell", "Charles Oakley", "Rajon Rondo", "Udonis Haslem", "Mike Miller", "Jarron Collins", "Darrell Armstrong", "Chris Jent",
    "Penny Hardaway", "Chris Mullin", "Clyde Drexler", "Kevin Garnett", "Magic Johnson", "Elgin Baylor", "Dan Issel", "Kevin Loughery",
    "Dave Joerger", "Brian Hill", "Bob Hill", "Jim Boylan", "Kelvin Sampson", "Tim Floyd", "Jim O'Brien", "Alvin Robertson",
    "Mark Aguirre", "Dale Ellis", "Ron Harper", "Tom Gugliotta", "Steve Smith", "Jamal Mashburn"]
NBA_SHOE = ["Michael Jordan", "Kobe Bryant", "LeBron James", "Stephen Curry", "Kevin Durant", "Giannis Antetokounmpo", "Luka Dončić",
    "Jayson Tatum", "Kyrie Irving", "James Harden", "Damian Lillard", "Russell Westbrook", "Paul George", "Ja Morant", "Zion Williamson",
    "Anthony Edwards", "LaMelo Ball", "Derrick Rose", "Dwyane Wade", "Klay Thompson", "Kawhi Leonard", "Shaquille O'Neal",
    "Allen Iverson", "Anfernee Hardaway", "Grant Hill", "Kevin Garnett", "Tracy McGrady", "Chris Paul", "Carmelo Anthony",
    "Devin Booker", "Shai Gilgeous-Alexander", "Donovan Mitchell", "Trae Young", "Patrick Ewing", "Charles Barkley", "Scottie Pippen",
    "Gary Payton", "Vince Carter", "Jimmy Butler", "Dwight Howard", "Gilbert Arenas", "Jalen Brunson", "Joel Embiid"]
NBA_SHOE_NEAR = ["Tim Duncan", "Gordon Hayward", "Rajon Rondo", "Andrew Wiggins", "C.J. McCollum", "Kemba Walker", "Kevin Love", "Tyrese Haliburton",
    "Jamal Murray", "Rudy Gay", "Dirk Nowitzki", "Steve Francis", "Stephon Marbury", "Chris Webber", "Jason Kidd", "Penny Hardaway",
    "Reggie Miller", "Dominique Wilkins", "Clyde Drexler", "Hakeem Olajuwon", "Karl Malone", "John Stockton", "David Robinson",
    "Alonzo Mourning", "Larry Johnson", "Spud Webb", "Jerry Stackhouse", "Antoine Walker", "Ray Allen", "Baron Davis", "Amar'e Stoudemire",
    "Kevin Martin", "Lonzo Ball", "Paolo Banchero", "Victor Wembanyama", "Nikola Jokić", "Jamal Crawford", "Chauncey Billups", "Brandon Ingram",
    "Tyler Herro", "Evan Mobley", "Scoot Henderson", "Cade Cunningham", "De'Aaron Fox", "Kyle Kuzma", "Ben Wallace", "Rasheed Wallace",
    "Jason Williams", "Jimmy Butler", "Anthony Davis", "Bradley Beal", "Pascal Siakam", "Kristaps Porziņģis", "Julius Randle", "Kyle Lowry"]
NBA_PREP = ["Kobe Bryant", "Kevin Garnett", "LeBron James", "Dwight Howard", "Tracy McGrady", "Jermaine O'Neal", "Amar'e Stoudemire",
    "Rashard Lewis", "Al Harrington", "Tyson Chandler", "Eddy Curry", "Kwame Brown", "Monta Ellis", "J.R. Smith", "Josh Smith",
    "Andrew Bynum", "Kendrick Perkins", "Sebastian Telfair", "Darius Miles", "DeShawn Stevenson", "Gerald Green", "Martell Webster",
    "Lou Williams", "Shaun Livingston", "Al Jefferson", "Dorell Wright", "C.J. Miles", "Amir Johnson", "Travis Outlaw", "Ndudi Ebi",
    "Leon Smith", "Jonathan Bender", "Korleone Young", "Ellis Richardson", "DeSagana Diop", "Robert Swift", "Bill Willoughby",
    "Darryl Dawkins", "Moses Malone", "Andray Blatche", "Taj Gibson"]
NBA_PREP_NEAR = ["Shawn Kemp", "LaMelo Ball", "Jalen Green", "Scoot Henderson", "Amen Thompson", "Ausar Thompson", "Brandon Jennings",
    "Emmanuel Mudiay", "Terrance Ferguson", "Thon Maker", "Satnam Singh", "Mitchell Robinson", "Darius Bazley", "RJ Hampton",
    "Jonathan Kuminga", "Dyson Daniels", "MarJon Beauchamp", "Jaden Hardy", "Taj Gibson", "Andray Blatche", "Lenny Cooke"]
NBA_BRO = ["Stephen Curry", "Seth Curry", "Giannis Antetokounmpo", "Thanasis Antetokounmpo", "Kostas Antetokounmpo",
    "Jrue Holiday", "Justin Holiday", "Aaron Holiday", "Brook Lopez", "Robin Lopez", "Marcus Morris", "Markieff Morris",
    "Mason Plumlee", "Miles Plumlee", "Marshall Plumlee", "Lonzo Ball", "LiAngelo Ball", "LaMelo Ball", "Tyler Zeller", "Cody Zeller",
    "Luke Zeller", "Pau Gasol", "Marc Gasol", "Horace Grant", "Harvey Grant", "Jason Collins", "Jarron Collins", "Dominique Wilkins",
    "Gerald Wilkins", "Caleb Martin", "Cody Martin", "Franz Wagner", "Moritz Wagner", "Amen Thompson", "Ausar Thompson",
    "Bernard King", "Albert King", "Jon Barry", "Brent Barry", "Drew Barry", "Jim Paxson", "John Paxson", "Keegan Murray", "Kris Murray",
    "Taylor Griffin", "Blake Griffin", "Tyler Hansbrough", "Ben Hansbrough", "Jalen Williams", "Cody Williams", "Mychel Thompson",
    "Klay Thompson"]
# sons whose fathers played in the NBA (Al Horford: Tito Horford; Jalen Rose: Jimmy Walker; Danny Manning: Ed Manning;
# Danny Schayes: Dolph; Jon/Brent/Drew Barry: Rick; Patrick Ewing Jr.: Patrick; Larry Drew II: Larry Drew)
NBA_DAD = ["Stephen Curry", "Seth Curry", "Kobe Bryant", "Klay Thompson", "Mychel Thompson", "Austin Rivers", "Tim Hardaway Jr.",
    "Glenn Robinson III", "Gary Payton II", "Larry Nance Jr.", "Luke Walton", "Mike Bibby", "Jalen Brunson", "Domantas Sabonis",
    "Andrew Wiggins", "Nick Wiggins", "Gary Trent Jr.", "Scotty Pippen Jr.", "Bronny James", "Jaren Jackson Jr.", "Kenyon Martin Jr.",
    "Cole Anthony", "Jon Barry", "Brent Barry", "Drew Barry", "Jalen Rose", "Al Horford", "Danny Manning", "Danny Schayes",
    "Patrick Ewing Jr.", "Larry Drew II"]
NBA_DAD_NEAR = ["Jaden Ivey", "Kelly Oubre Jr.", "Jabari Parker", "Kevin Porter Jr.", "Gerald Henderson", "Wesley Matthews", "Kyle Anderson",
    "Derek Fisher", "Tim Duncan", "Steve Kerr", "Taurean Prince", "Jamal Murray", "Zach LaVine", "Dennis Smith Jr.", "Shareef O'Neal",
    "Isaiah Stewart", "Jared Butler", "Kris Dunn", "Derrick Jones Jr."]

NBA_YUGO = {"Serbia", "Yugoslavia", "Croatia", "Slovenia", "Bosnia and Herzegovina", "Montenegro", "North Macedonia", "Macedonia", "Serbia and Montenegro"}
AFRICA = {"Nigeria", "Cameroon", "Congo", "DR Congo", "Democratic Republic of the Congo", "Senegal", "Sudan", "South Sudan", "Mali", "Guinea",
          "Ghana", "Egypt", "Angola", "Gabon", "Tanzania", "Cape Verde", "Ivory Coast", "Côte d'Ivoire", "Morocco", "Tunisia", "Kenya", "Uganda"}

def nba_seasons():
    """pid -> season -> stat row (the TOT row for traded players) and league games that season"""
    rows = csv.DictReader(open(os.path.join(RAW, "bball-reference-datasets", "Data", "Player Totals.csv"), encoding="utf-8"))
    S = collections.defaultdict(dict); MULTI = {"TOT", "2TM", "3TM", "4TM", "5TM"}
    for r in rows:
        if r["lg"] != "NBA": continue
        s = int(r["season"])
        if r["team"] in MULTI or s not in S[r["player_id"]]: S[r["player_id"]][s] = r
    return S

def f(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0

NBA_LEN = {1999: 50, 2012: 66, 2020: 72, 2021: 72}   # shortened seasons (2020: most teams ~72 incl. bubble)
def nba_qual(r, s, stat):
    """Basketball-Reference's leader rules: 70% of games (58 of 82) since 2014; before that 70 games or a total"""
    g = f(r["g"]); n = NBA_LEN.get(s, 82)
    if s >= 2014: return g >= round(0.7 * n) if stat != "x3p" else True
    floor = {"pts": 1400, "trb": 800, "ast": 400, "stl": 125, "blk": 100}.get(stat, 10 ** 9)
    return g >= round(70 * n / 82) or f(r[stat]) >= floor * n / 82

def nba(add, era, P_all):
    S = nba_seasons()
    ids = set(era)
    # league leaders (per game) and huge seasons
    lead = collections.defaultdict(set)
    for stat in ("pts", "trb", "ast", "stl", "blk"):
        best = {}
        for pid, ss in S.items():
            for s, r in ss.items():
                if s < 1980 or not f(r["g"]) or not nba_qual(r, s, stat): continue
                v = f(r[stat]) / f(r["g"])
                if s not in best or v > best[s][0] + 1e-9: best[s] = (v, {pid})
                elif abs(v - best[s][0]) < 1e-9: best[s][1].add(pid)
        for s, (v, w) in best.items():
            if s <= 2026: lead[stat] |= w
    add("title:pts", "title", "Won a scoring title", lead["pts"])
    add("title:trb", "title", "Led the league in rebounding", lead["trb"])
    add("title:ast", "title", "Led the league in assists", lead["ast"])
    add("title:stl", "title", "Led the league in steals", lead["stl"])
    add("title:blk", "title", "Led the league in blocks", lead["blk"])
    big = collections.defaultdict(set); near = collections.defaultdict(set)
    for pid, ss in S.items():
        for s, r in ss.items():
            g = f(r["g"])
            if s < 1980 or not g: continue
            q = nba_qual(r, s, "pts")
            if q and f(r["pts"]) / g >= 30: big["30"].add(pid)
            if f(r["pts"]) / g >= 29.5: near["30"].add(pid)
            if q and f(r["ast"]) / g >= 10: big["10a"].add(pid)
            if f(r["ast"]) / g >= 9.7: near["10a"].add(pid)
            if q and f(r["trb"]) / g >= 15: big["15r"].add(pid)
            if f(r["trb"]) / g >= 14.6: near["15r"].add(pid)
            if f(r["x3p"]) >= 300: big["300"].add(pid)
            if f(r["x3p"]) >= 285: near["300"].add(pid)
            fga, x3a, fta = f(r["fga"]), f(r["x3pa"]), f(r["fta"])
            if fga and x3a and fta and f(r["fg"]) >= 300 and f(r["x3p"]) >= 82 and f(r["ft"]) >= 125:
                if f(r["fg"]) / fga >= .5 and f(r["x3p"]) / x3a >= .4 and f(r["ft"]) / fta >= .9: big["5040"].add(pid)
            if fga and x3a and fta and f(r["fg"]) / fga >= .49 and f(r["x3p"]) / x3a >= .39 and f(r["ft"]) / fta >= .89: near["5040"].add(pid)
    add("season:30", "season", "Averaged 30+ points in a season", big["30"], near=near["30"])
    add("season:10a", "season", "Averaged 10+ assists in a season", big["10a"], near=near["10a"])
    add("season:15r", "season", "Averaged 15+ rebounds in a season", big["15r"], near=near["15r"])
    add("season:300", "season", "Made 300+ threes in one season", big["300"], near=near["300"])
    big["5040"] |= by_names(P_all, ["Dirk Nowitzki"], "5040")    # 2006-07: 72 threes, under today's minimum, but on the official list
    add("season:5040", "season", "Had a 50-40-90 shooting season", big["5040"], near=near["5040"] | big["5040"])

    idx = name_index(P_all)
    nm = lambda L, tag: by_names(P_all, L, tag, idx)
    add("honor:fmvp", "honor", "Won Finals MVP", nm(NBA_FMVP, "fmvp"))
    add("contest:dunk", "contest", "Won the Slam Dunk Contest", nm(NBA_DUNK, "dunk"), near=nm(NBA_DUNK + NBA_DUNK_NEAR, "dunk"))
    add("contest:3pt", "contest", "Won the Three-Point Contest", nm(NBA_3PT, "3pt"))
    add("coach", "coach", "Later an NBA head coach", nm(NBA_COACH, "coach"), near=nm(NBA_COACH + NBA_COACH_NEAR, "coach"))
    add("shoe", "shoe", "Had his own signature shoe", nm(NBA_SHOE, "shoe"), near=nm(NBA_SHOE + NBA_SHOE_NEAR, "shoe"))
    add("prep", "prep", "Went to the NBA straight from high school", nm(NBA_PREP, "prep"), near=nm(NBA_PREP + NBA_PREP_NEAR, "prep"))
    family_links(add, P_all, P_all, NBA_BRO, NBA_DAD, "NBA")

    from common import CHAMPS
    with_star(add, {pid: P_all[pid] for pid in ids}, CHAMPS, "abbr",
              ["Michael Jordan", "Kobe Bryant", "Tim Duncan", "LeBron James", "Stephen Curry"], "a title")
    E = {pid: P_all[pid] for pid in ids}
    for p in E.values():
        for s in p["path"]: s.setdefault("nick", s["full"].split()[-1] if not s["full"].endswith("Blazers") else "Trail Blazers")
    rivals(add, E, [("Lakers", "Celtics", "Played for both the Lakers and Celtics"), ("Lakers", "Clippers", "Played for both the Lakers and Clippers"),
                    ("Knicks", "Nets", "Played for both the Knicks and Nets"), ("Bulls", "Pistons", "Played for both the Bulls and Pistons")], key="nick")
    # traded before playing a game for the team that drafted him (draft-day and offseason deals): franchises, not names,
    # so a team that moved (SuperSonics to Thunder, Nets to Brooklyn) still counts as the same team
    FR = {"SEA": "OKC", "NJN": "BRK", "CHH": "NOP", "CHA": "CHO", "NOH": "NOP", "NOK": "NOP", "VAN": "MEM", "WSB": "WAS", "KCK": "SAC",
          "SDC": "LAC", "BUF": "LAC"}
    fr = lambda a: FR.get(a, a)
    full2abbr = {}
    for p in P_all.values():
        for s in p["path"]: full2abbr[(s["full"], s["from"])] = s["abbr"]
    rows = csv.DictReader(open(os.path.join(RAW, "bball-reference-datasets", "Data", "Draft Pick History.csv"), encoding="utf-8"))
    dtm = {r["player_id"]: r["tm"] for r in rows if r["lg"] == "NBA" and r["player_id"]}
    traded = {pid for pid in ids if pid in dtm and P_all[pid]["draft"] and P_all[pid]["draft"]["year"] >= 1980
              and fr(dtm[pid]) != fr(P_all[pid]["path"][0]["abbr"])}
    add("dday", "dday", "Never played for the team that drafted him", traded)
    # birthplaces (ESPN): only players we have one for can share a board with these links
    import json
    bp = os.path.join(RAW, "espn", "nba-birth.json")
    if os.path.exists(bp):
        B = json.load(open(bp, encoding="utf-8"))
        cty = {pid: (B[P_all[pid]["name"]] or {}).get("country") for pid in ids if P_all[pid]["name"] in B and B[P_all[pid]["name"]]}
        known = set(cty)
        known_links(add, P_all, [
            ("bx:can", "Born in Canada", {p for p, c in cty.items() if c == "Canada"}),
            ("bx:fra", "Born in France", {p for p, c in cty.items() if c == "France"}),
            ("bx:yug", "Born in the former Yugoslavia", {p for p, c in cty.items() if c in NBA_YUGO}),
            ("bx:afr", "Born in Africa", {p for p, c in cty.items() if c in AFRICA}),
            ("bx:aus", "Born in Australia or New Zealand", {p for p, c in cty.items() if c in ("Australia", "New Zealand")}),
        ], known)

# ================================================================== NFL
NFL_MVP = ["Brian Sipe", "Ken Anderson", "Mark Moseley", "Joe Theismann", "Dan Marino", "Marcus Allen", "Lawrence Taylor", "John Elway",
    "Boomer Esiason", "Joe Montana", "Thurman Thomas", "Steve Young", "Emmitt Smith", "Brett Favre", "Barry Sanders", "Terrell Davis",
    "Kurt Warner", "Marshall Faulk", "Rich Gannon", "Peyton Manning", "Steve McNair", "Shaun Alexander", "LaDainian Tomlinson", "Tom Brady",
    "Aaron Rodgers", "Adrian Peterson", "Cam Newton", "Matt Ryan", "Patrick Mahomes", "Lamar Jackson", "Josh Allen", "Matthew Stafford"]
NFL_SBMVP = ["Jim Plunkett", "Joe Montana", "John Riggins", "Marcus Allen", "Richard Dent", "Phil Simms", "Doug Williams", "Jerry Rice",
    "Ottis Anderson", "Mark Rypien", "Troy Aikman", "Emmitt Smith", "Steve Young", "Larry Brown", "Desmond Howard", "Terrell Davis",
    "John Elway", "Kurt Warner", "Ray Lewis", "Tom Brady", "Dexter Jackson", "Deion Branch", "Hines Ward", "Peyton Manning", "Eli Manning",
    "Santonio Holmes", "Drew Brees", "Aaron Rodgers", "Joe Flacco", "Malcolm Smith", "Von Miller", "Nick Foles", "Julian Edelman",
    "Patrick Mahomes", "Cooper Kupp", "Jalen Hurts", "Kenneth Walker III"]
NFL_SBQB = ["Jim Plunkett", "Joe Montana", "Joe Theismann", "Phil Simms", "Doug Williams", "Mark Rypien", "Troy Aikman", "Steve Young",
    "Brett Favre", "John Elway", "Kurt Warner", "Trent Dilfer", "Tom Brady", "Brad Johnson", "Ben Roethlisberger", "Peyton Manning",
    "Eli Manning", "Drew Brees", "Aaron Rodgers", "Joe Flacco", "Russell Wilson", "Nick Foles", "Patrick Mahomes", "Matthew Stafford",
    "Jalen Hurts", "Sam Darnold"]
NFL_HEISMAN = ["Tony Dorsett", "Earl Campbell", "Billy Sims", "Charles White", "George Rogers", "Marcus Allen", "Herschel Walker",
    "Mike Rozier", "Doug Flutie", "Bo Jackson", "Vinny Testaverde", "Tim Brown", "Barry Sanders", "Andre Ware", "Ty Detmer",
    "Desmond Howard", "Gino Torretta", "Rashaan Salaam", "Eddie George", "Danny Wuerffel", "Charles Woodson", "Ricky Williams",
    "Ron Dayne", "Chris Weinke", "Eric Crouch", "Carson Palmer", "Jason White", "Matt Leinart", "Reggie Bush", "Troy Smith", "Tim Tebow",
    "Sam Bradford", "Mark Ingram", "Cam Newton", "Robert Griffin III", "Johnny Manziel", "Jameis Winston", "Marcus Mariota",
    "Derrick Henry", "Lamar Jackson", "Baker Mayfield", "Kyler Murray", "Joe Burrow", "DeVonta Smith", "Bryce Young", "Caleb Williams",
    "Jayden Daniels", "Travis Hunter"]
NFL_2000 = ["Eric Dickerson", "Barry Sanders", "Terrell Davis", "Jamal Lewis", "Chris Johnson", "Adrian Peterson", "Derrick Henry", "Saquon Barkley"]
NFL_5000 = ["Dan Marino", "Drew Brees", "Tom Brady", "Matthew Stafford", "Peyton Manning", "Ben Roethlisberger", "Patrick Mahomes",
    "Jameis Winston", "Justin Herbert"]
NFL_BRO = ["Peyton Manning", "Eli Manning", "J.J. Watt", "T.J. Watt", "Derek Watt", "Jason Kelce", "Travis Kelce", "Joey Bosa", "Nick Bosa",
    "Tiki Barber", "Ronde Barber", "Maurkice Pouncey", "Mike Pouncey", "Devin McCourty", "Jason McCourty", "Matt Hasselbeck",
    "Tim Hasselbeck", "Shannon Sharpe", "Sterling Sharpe", "Rob Gronkowski", "Chris Gronkowski", "Dan Gronkowski", "Clay Matthews",
    "Casey Matthews", "Ty Detmer", "Koy Detmer", "Champ Bailey", "Boss Bailey", "Kris Jenkins", "Cullen Jenkins", "Michael Bennett",
    "Martellus Bennett", "Derek Carr", "David Carr", "Chris Long", "Kyle Long", "Matt Kalil", "Ryan Kalil", "Josh McCown", "Luke McCown"]
NFL_DAD = ["Peyton Manning", "Eli Manning", "Clay Matthews", "Casey Matthews", "Kyle Long", "Chris Long", "Christian McCaffrey",
    "Nick Bosa", "Joey Bosa", "Brian Griese", "Marvin Harrison Jr.", "Michael Pittman Jr.", "Patrick Surtain II", "Shedeur Sanders",
    "Shilo Sanders", "Joey Porter Jr.", "Kellen Winslow II"]
NFL_HBCU = {"Jackson St.", "Jackson State", "Grambling St.", "Grambling", "Grambling State", "Southern", "Southern U.", "Southern University",
    "Alcorn St.", "Alcorn State", "Miss. Valley St.", "Mississippi Valley State", "Tennessee St.", "Tennessee State", "Florida A&M",
    "South Carolina St.", "South Carolina State", "North Carolina A&T", "N.C. A&T", "North Carolina Central", "Texas Southern",
    "Prairie View", "Prairie View A&M", "Savannah St.", "Savannah State", "Delaware St.", "Delaware State", "Morgan St.", "Morgan State",
    "Howard", "Hampton", "Norfolk St.", "Norfolk State", "Alabama St.", "Alabama State", "Alabama A&M", "Bethune-Cookman",
    "Arkansas-Pine Bluff", "Ark.-Pine Bluff", "Virginia Union", "Virginia St.", "Winston-Salem St.", "Fort Valley St.", "Albany St.",
    "Central St. (OH)", "Kentucky St.", "Langston", "Lincoln (MO)", "Elizabeth City St.", "Fayetteville St.", "Johnson C. Smith",
    "Livingstone", "Saint Augustine's", "Shaw", "Tuskegee", "Miles", "Clark Atlanta", "Morehouse", "Benedict", "Lane", "Stillman",
    "Texas College", "Bowie St.", "Cheyney", "West Virginia St.", "Edward Waters"}

def nfl(add, E, P_all):
    idx = name_index(P_all)
    nm = lambda L, tag: by_names(P_all, L, tag, idx)
    active25 = lambda pos: {pid for pid, p in P_all.items() if p["to"] >= 2025 and p["pos"] == pos}
    add("honor:mvp", "honor", "Won NFL MVP", nm(NFL_MVP, "mvp"))
    add("honor:sbmvp", "honor", "Won Super Bowl MVP", nm(NFL_SBMVP, "sbmvp"))
    add("honor:sbqb", "honor", "Started at QB in a Super Bowl win", nm(NFL_SBQB, "sbqb"))
    add("honor:heis", "honor", "Won the Heisman Trophy", nm(NFL_HEISMAN, "heisman"), hint="College football's top prize")
    s2000 = nm(NFL_2000, "2000")
    add("season:2000", "season", "Ran for 2,000 yards in a season", s2000, near=s2000 | active25("Running back"))
    s5000 = nm(NFL_5000, "5000")
    add("season:5000", "season", "Threw for 5,000 yards in a season", s5000, near=s5000 | active25("Quarterback"))
    family_links(add, P_all, P_all, NFL_BRO, NFL_DAD, "NFL")
    add("college:hbcu", "college", "Played college football at an HBCU", {pid for pid, p in E.items() if set(p["colleges"]) & NFL_HBCU})
    from sports import NFL_CHAMPS
    with_star(add, E, NFL_CHAMPS, "t", ["Patrick Mahomes", "Peyton Manning"], "a Super Bowl")   # not Brady: 120+ teammates won with him, too broad
    rivals(add, E, [("Jets", "Giants", "Played for both the Jets and Giants"), ("Packers", "Bears", "Played for both the Packers and Bears"),
                    ("Cowboys", "Eagles", "Played for both the Cowboys and Eagles"), ("Patriots", "Jets", "Played for both the Patriots and Jets")])

# ================================================================== NHL
NHL_CUP_CAPT = ["Denis Potvin", "Wayne Gretzky", "Bob Gainey", "Lanny McDonald", "Mark Messier", "Mario Lemieux", "Guy Carbonneau",
    "Scott Stevens", "Joe Sakic", "Steve Yzerman", "Derian Hatcher", "Dave Andreychuk", "Rod Brind'Amour", "Scott Niedermayer",
    "Nicklas Lidstrom", "Sidney Crosby", "Jonathan Toews", "Zdeno Chara", "Dustin Brown", "Alex Ovechkin", "Alex Pietrangelo",
    "Steven Stamkos", "Gabriel Landeskog", "Mark Stone", "Aleksander Barkov", "Jordan Staal"]
NHL_BRO = ["Henrik Sedin", "Daniel Sedin", "Eric Staal", "Jordan Staal", "Marc Staal", "Jared Staal", "Matthew Tkachuk", "Brady Tkachuk",
    "Quinn Hughes", "Jack Hughes", "Luke Hughes", "Brent Sutter", "Brian Sutter", "Darryl Sutter", "Duane Sutter", "Rich Sutter",
    "Ron Sutter", "Peter Stastny", "Anton Stastny", "Marian Stastny", "Joe Mullen", "Brian Mullen", "P.K. Subban",
    "Paul Kariya", "Steve Kariya", "Scott Niedermayer", "Rob Niedermayer", "Keith Primeau", "Wayne Primeau", "Wayne Gretzky",
    "Brent Gretzky", "William Nylander", "Alexander Nylander", "Andrei Kostitsyn", "Sergei Kostitsyn", "Saku Koivu", "Mikko Koivu",
    "Marian Hossa", "Marcel Hossa", "Pavel Bure", "Valeri Bure", "Jamie Benn", "Jordie Benn", "Luke Schenn", "Brayden Schenn",
    "Reilly Smith", "Brendan Smith", "Mikael Granlund", "Markus Granlund", "Henrik Lundqvist",
    "Joel Lundqvist", "Neal Broten", "Aaron Broten", "Paul Broten", "Geoff Courtnall", "Russ Courtnall", "Dale Hunter", "Dave Hunter",
    "Mark Hunter", "Eric Lindros", "Brett Lindros", "Chris Pronger", "Sean Pronger", "Tuomo Ruutu", "Jarkko Ruutu", "Kevin Dineen",
    "Gord Dineen", "Peter Dineen"]
NHL_DAD = ["Matthew Tkachuk", "Brady Tkachuk", "Brett Hull", "Paul Stastny", "Max Domi", "Sam Reinhart", "Griffin Reinhart",
    "Jake Sanderson", "Kasperi Kapanen", "William Nylander", "Alexander Nylander", "Jakob Chychrun"]

def nhl_seasons():
    S = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(RAW, "nhl_NHL", "data", "skaters_by_season_summary.csv"), encoding="utf-8")):
        y = int(r["seasonId"][4:]); S[r["playerId"]][y] = r
    return S

def nhl(add, E, P_all):
    S = nhl_seasons()
    g50, p100, g50n, p100n = set(), set(), set(), set()
    best_g, best_p = {}, {}
    for pid, ss in S.items():
        for y, r in ss.items():
            if y < 1980: continue
            g, pt = f(r["goals"]), f(r["points"])
            if g >= 60: g50.add(pid)          # 60 and 120, not 50 and 100: those fit too many stars to make a fair board
            if g >= 58: g50n.add(pid)
            if pt >= 120: p100.add(pid)
            if pt >= 117: p100n.add(pid)
            if y <= 2026:
                if y not in best_g or g > best_g[y][0]: best_g[y] = (g, {pid})
                elif g == best_g[y][0]: best_g[y][1].add(pid)
                k = (pt, g)                       # the Art Ross goes to the player with more goals on a points tie
                if y not in best_p or k > best_p[y][0]: best_p[y] = (k, {pid})
                elif k == best_p[y][0]: best_p[y][1].add(pid)
    add("season:60g", "season", "Scored 60 goals in a season", g50, near=g50n)
    add("season:120p", "season", "Had a 120-point season", p100, near=p100n)
    add("title:g", "title", "Led the NHL in goals", {p for _, w in best_g.values() for p in w})
    add("title:p", "title", "Won the scoring title (Art Ross)", {p for _, w in best_p.values() for p in w})
    idx = name_index(P_all)
    nm = lambda L, tag: by_names(P_all, L, tag, idx)
    add("honor:capt", "honor", "Captained a Stanley Cup winner", nm(NHL_CUP_CAPT, "captains"))
    family_links(add, P_all, P_all, NHL_BRO, NHL_DAD, "NHL")
    from sports import NHL_CHAMPS
    with_star(add, E, NHL_CHAMPS, "abbr", ["Wayne Gretzky", "Mario Lemieux", "Sidney Crosby", "Steve Yzerman", "Joe Sakic"], "the Cup")
    rivals(add, E, [("Maple Leafs", "Canadiens", "Played for both the Maple Leafs and Canadiens"), ("Oilers", "Flames", "Played for both the Oilers and Flames"),
                    ("Rangers", "Islanders", "Played for both the Rangers and Islanders"), ("Penguins", "Flyers", "Played for both the Penguins and Flyers"),
                    ("Bruins", "Canadiens", "Played for both the Bruins and Canadiens")])

# ================================================================== MLB
MLB_PERFECT = ["Len Barker", "Mike Witt", "Tom Browning", "Dennis Martinez", "Kenny Rogers", "David Wells", "David Cone", "Randy Johnson",
    "Mark Buehrle", "Dallas Braden", "Roy Halladay", "Philip Humber", "Matt Cain", "Félix Hernández", "Domingo Germán"]
MLB_BRO = ["Bengie Molina", "José Molina", "Yadier Molina", "B.J. Upton", "Justin Upton", "Pedro Martínez", "Ramón Martínez",
    "Jason Giambi", "Jeremy Giambi", "Bret Boone", "Aaron Boone", "Jered Weaver", "Jeff Weaver", "Roberto Alomar", "Sandy Alomar Jr.",
    "Phil Niekro", "Joe Niekro", "Corey Seager", "Kyle Seager", "Tony Gwynn", "Chris Gwynn", "Cal Ripken Jr.", "Billy Ripken",
    "Jose Canseco", "Ozzie Canseco", "Greg Maddux", "Mike Maddux", "George Brett", "Ken Brett", "Brian Giles", "Marcus Giles",
    "J.D. Drew", "Stephen Drew", "Tom Glavine", "Mike Glavine", "Rickie Weeks", "Jemile Weeks", "Yuli Gurriel", "Lourdes Gurriel Jr.",
    "Andy Benes", "Alan Benes", "Vladimir Guerrero", "Wilton Guerrero", "Livan Hernández", "Orlando Hernández", "Dmitri Young", "Delmon Young"]
MLB_DAD = ["Ken Griffey Jr.", "Barry Bonds", "Prince Fielder", "Vladimir Guerrero Jr.", "Fernando Tatis Jr.",
    "Bo Bichette", "Cavan Biggio", "Bret Boone", "Aaron Boone", "Bob Boone", "Roberto Alomar", "Sandy Alomar Jr.", "Moisés Alou",
    "Tony Gwynn Jr.", "Jose Cruz Jr.", "Todd Hundley", "Dee Strange-Gordon", "Eduardo Pérez", "Bobby Witt Jr.", "Jackson Holliday",
    "Kody Clemens", "Dante Bichette Jr."]

def mlb_seasons():
    B = collections.defaultdict(lambda: collections.defaultdict(collections.Counter)); lgs = {}
    for r in csv.DictReader(open(os.path.join(RAW, "mlb_Batting.csv"), encoding="utf-8")):
        y = int(r["yearID"]);
        if y < 1980: continue
        for k in ("G", "AB", "H", "HR", "SB", "BB", "HBP", "SF", "SH"): B[r["playerID"]][y][k] += f(r[k])
        lgs[(r["playerID"], y)] = r["lgID"]
    Pt = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for r in csv.DictReader(open(os.path.join(RAW, "mlb_Pitching.csv"), encoding="utf-8")):
        y = int(r["yearID"])
        if y < 1980: continue
        for k in ("W", "SO", "SV", "IPouts"): Pt[r["playerID"]][y][k] += f(r[k])
    G = collections.defaultdict(lambda: 162)
    for r in csv.DictReader(open(os.path.join(RAW, "mlb_Teams.csv"), encoding="utf-8")):
        y = int(r["yearID"])
        if y >= 1980: G[y] = max(G[y] if y in G else 0, int(f(r["G"])))
    return B, Pt, lgs, G

def mlb(add, E, P_all):
    B, Pt, lgs, G = mlb_seasons()
    big, near = collections.defaultdict(set), collections.defaultdict(set)
    hr_lead, bat_lead = {}, {}
    for pid, ss in B.items():
        for y, c in ss.items():
            if c["HR"] >= 50: big["50hr"].add(pid)
            if c["HR"] >= 48: near["50hr"].add(pid)
            if c["HR"] >= 40 and c["SB"] >= 40: big["4040"].add(pid)
            if c["HR"] >= 38 and c["SB"] >= 38: near["4040"].add(pid)
            if c["H"] >= 200: big["200h"].add(pid)
            if c["H"] >= 196: near["200h"].add(pid)
            if y > 2025: continue
            lg = lgs.get((pid, y))   # a traded player can't lead "his league" cleanly: skip mixed seasons for titles
            key = (y, lg)
            if key not in hr_lead or c["HR"] > hr_lead[key][0]: hr_lead[key] = (c["HR"], {pid})
            elif c["HR"] == hr_lead[key][0]: hr_lead[key][1].add(pid)
            pa = c["AB"] + c["BB"] + c["HBP"] + c["SF"] + c["SH"]
            if pa >= 3.1 * G[y] and c["AB"]:
                avg = c["H"] / c["AB"]
                if key not in bat_lead or avg > bat_lead[key][0]: bat_lead[key] = (avg, {pid})
    for pid, ss in Pt.items():
        for y, c in ss.items():
            if c["W"] >= 20: big["20w"].add(pid)
            if c["W"] >= 19: near["20w"].add(pid)
            if c["SO"] >= 300: big["300k"].add(pid)
            if c["SO"] >= 290: near["300k"].add(pid)
            if c["SV"] >= 50: big["50sv"].add(pid)
            if c["SV"] >= 48: near["50sv"].add(pid)
    add("season:50hr", "season", "Hit 50 home runs in a season", big["50hr"], near=near["50hr"])
    add("season:4040", "season", "Had a 40-homer, 40-steal season", big["4040"], near=near["4040"])
    add("season:200h", "season", "Had a 200-hit season", big["200h"], near=near["200h"])
    add("season:20w", "season", "Won 20 games in a season", big["20w"], near=near["20w"])
    add("season:300k", "season", "Struck out 300 in a season", big["300k"], near=near["300k"])
    add("season:50sv", "season", "Saved 50 games in a season", big["50sv"], near=near["50sv"])
    add("title:hr", "title", "Led his league in home runs", {p for _, w in hr_lead.values() for p in w})
    add("title:avg", "title", "Won a batting title", {p for _, w in bat_lead.values() for p in w})
    idx = name_index(P_all)
    nm = lambda L, tag: by_names(P_all, L, tag, idx)
    add("honor:perfect", "honor", "Threw a perfect game", nm(MLB_PERFECT, "perfect"))
    asg = {pid for pid, p in P_all.items() if any(a == "asgmvp" for a, _ in p["awards"])}
    if asg: add("honor:asgmvp", "honor", "Won All-Star Game MVP", asg)
    family_links(add, P_all, P_all, MLB_BRO, MLB_DAD, "majors")
    import collections as _c
    champs = {}
    for r in csv.DictReader(open(os.path.join(RAW, "mlb_Teams.csv"), encoding="utf-8")):
        if r["WSWin"] == "Y": champs[int(r["yearID"])] = r["teamID"]
    with_star(add, E, champs, "abbr", ["Derek Jeter", "David Ortiz", "Buster Posey"], "a World Series")
    rivals(add, E, [("Yankees", "Red Sox", "Played for both the Yankees and Red Sox"), ("Dodgers", "Giants", "Played for both the Dodgers and Giants"),
                    ("Cubs", "Cardinals", "Played for both the Cubs and Cardinals"), ("Yankees", "Mets", "Played for both the Yankees and Mets")])

# ================================================================== soccer (data from 2012-13 on)
SOC_BALLON = ["Lionel Messi", "Cristiano Ronaldo", "Luka Modrić", "Karim Benzema", "Rodri", "Ousmane Dembélé", "Kaká"]
SOC_BOOT = ["Robin van Persie", "Luis Suárez", "Sergio Agüero", "Harry Kane", "Mohamed Salah", "Sadio Mané", "Pierre-Emerick Aubameyang",
    "Jamie Vardy", "Heung-min Son", "Erling Haaland", "Didier Drogba", "Dimitar Berbatov", "Carlos Tevez", "Nicolas Anelka",
    "Cristiano Ronaldo", "Thierry Henry", "Ruud van Nistelrooy", "Alan Shearer", "Michael Owen", "Jimmy Floyd Hasselbaink",
    "Kevin Phillips", "Chris Sutton", "Dion Dublin", "Dwight Yorke", "Andy Cole", "Les Ferdinand"]
WORLD_CUP = {
    2010: ("Spain", ["Iker Casillas", "Pepe Reina", "Víctor Valdés", "Carles Puyol", "Gerard Piqué", "Sergio Ramos", "Joan Capdevila",
        "Álvaro Arbeloa", "Raúl Albiol", "Carlos Marchena", "Javi Martínez", "Xavi", "Andrés Iniesta", "Sergio Busquets", "Xabi Alonso",
        "Cesc Fàbregas", "David Silva", "Juan Mata", "Jesús Navas", "Pedro", "David Villa", "Fernando Torres", "Fernando Llorente"]),
    2014: ("Germany", ["Manuel Neuer", "Roman Weidenfeller", "Ron-Robert Zieler", "Philipp Lahm", "Jérôme Boateng", "Mats Hummels",
        "Per Mertesacker", "Benedikt Höwedes", "Erik Durm", "Kevin Großkreutz", "Matthias Ginter", "Bastian Schweinsteiger", "Sami Khedira",
        "Toni Kroos", "Mesut Özil", "Mario Götze", "Thomas Müller", "Julian Draxler", "Christoph Kramer", "Lukas Podolski",
        "André Schürrle", "Miroslav Klose"]),
    2018: ("France", ["Hugo Lloris", "Steve Mandanda", "Alphonse Areola", "Benjamin Pavard", "Raphaël Varane", "Samuel Umtiti",
        "Lucas Hernández", "Presnel Kimpembe", "Benjamin Mendy", "Djibril Sidibé", "Adil Rami", "N'Golo Kanté", "Paul Pogba",
        "Blaise Matuidi", "Corentin Tolisso", "Steven N'Zonzi", "Thomas Lemar", "Antoine Griezmann", "Kylian Mbappé", "Olivier Giroud",
        "Ousmane Dembélé", "Nabil Fekir", "Florian Thauvin"]),
    2022: ("Argentina", ["Emiliano Martínez", "Franco Armani", "Gerónimo Rulli", "Nahuel Molina", "Gonzalo Montiel", "Cristian Romero",
        "Nicolás Otamendi", "Lisandro Martínez", "Germán Pezzella", "Juan Foyth", "Nicolás Tagliafico", "Marcos Acuña", "Rodrigo De Paul",
        "Leandro Paredes", "Enzo Fernández", "Alexis Mac Allister", "Guido Rodríguez", "Exequiel Palacios", "Alejandro Gómez", "Thiago Almada",
        "Lionel Messi", "Ángel Di María", "Lautaro Martínez", "Julián Álvarez", "Ángel Correa", "Paulo Dybala"]),
}
SOC_BRO = ["Eden Hazard", "Thorgan Hazard", "Kylian Hazard", "Granit Xhaka", "Taulant Xhaka", "Jérôme Boateng", "Kevin-Prince Boateng",
    "Romelu Lukaku", "Jordan Lukaku", "Paul Pogba", "Florentin Pogba", "Mathias Pogba", "Lucas Hernández", "Theo Hernández", "Thiago Alcántara",
    "Iñaki Williams", "Nico Williams", "Yaya Touré", "Kolo Touré", "André Ayew", "Jordan Ayew", "Lars Bender", "Sven Bender",
    "Gary Neville", "Phil Neville", "Marcus Thuram", "Khéphren Thuram"]
SOC_DAD = ["Federico Chiesa", "Justin Kluivert", "Daniel Maldini", "Marcus Thuram", "Khéphren Thuram", "Giovanni Simeone", "André Ayew",
    "Jordan Ayew", "Timothy Weah", "Erling Haaland", "Kasper Schmeichel", "Thiago Alcántara", "Sergio Busquets", "Xabi Alonso",
    "Lucas Hernández", "Theo Hernández", "Daley Blind", "Ianis Hagi", "Giovanni Reyna"]

def soccer(add, E, P_all):
    idx = name_index(P_all)
    nm = lambda L, tag: by_names(P_all, L, tag, idx)
    add("honor:ballon", "honor", "Won the Ballon d'Or", nm(SOC_BALLON, "ballon"))
    add("honor:boot", "honor", "Won the Premier League Golden Boot", nm(SOC_BOOT, "boot"))
    wc, near = set(), set()
    for y, (nat, squad) in WORLD_CUP.items():
        s = nm(squad, f"wc{y}"); wc |= s
        near |= {pid for pid, p in P_all.items() if p["nat"] == nat and int(p["from"]) <= y + 1}   # anyone from that country around then
    add("honor:wc", "honor", "Won the World Cup", wc, near=near | wc)
    sur = same_surname(P_all)
    b = nm(SOC_BRO, "brothers"); d = nm(SOC_DAD, "fathers")
    add("fam:bro", "family", "His brother is also a pro footballer", b, near=sur | b)
    add("fam:dad", "family", "His dad was also a pro footballer", d, near=sur | d)
    rivals(add, E, [("Real Madrid", "Barcelona", "Played for both Real Madrid and Barcelona"), ("Man Utd", "Man City", "Played for both Man Utd and Man City"),
                    ("Arsenal", "Tottenham", "Played for both Arsenal and Tottenham"), ("Liverpool", "Man Utd", "Played for both Liverpool and Man Utd"),
                    ("Inter Milan", "AC Milan", "Played for both Inter and AC Milan"), ("Liverpool", "Everton", "Played for both Liverpool and Everton"),
                    ("Roma", "Lazio", "Played for both Roma and Lazio"), ("Dortmund", "Bayern", "Played for both Dortmund and Bayern"),
                    ("Juventus", "Inter Milan", "Played for both Juventus and Inter"), ("Atlético Madrid", "Real Madrid", "Played for both Atlético and Real Madrid"),
                    ("Chelsea", "Arsenal", "Played for both Chelsea and Arsenal"), ("PSG", "Marseille", "Played for both PSG and Marseille")])
