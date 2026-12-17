"""Match players to their ESPN athlete ids, for headshots the site links to (a.espncdn.com). Nothing is downloaded
but the ids: the site loads each picture straight from ESPN.

For every name a sport's puzzles can show (guess list, Pinpoint lists, Stack, Flip), born 1965 or later:
  ESPN search (site.web.api.espn.com) -> candidates in that league -> ESPN athlete record (sports.core.api.espn.com),
  kept only when the birth date matches ours exactly and ESPN has a headshot. NFL uses nflverse's espn_id first.
Names shared by two players with different birthdays are skipped, so a picture is never someone else's.

    python3 get_espn.py nba nfl nhl mlb        -> ../raw-data/espn/<sport>.json {name: espn id}
Then build/espn_ids.py writes them into the puzzle sets, and split.py.
"""
import os, sys, json, csv, time, urllib.request, urllib.parse, collections, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("SHOOTAROUND_RAW", os.path.join(HERE, "..", "raw-data"))
SETS = os.path.join(HERE, "sets"); OUT = os.path.join(RAW, "espn"); os.makedirs(OUT, exist_ok=True)
LEAGUE = {"nba": ("46", "basketball/leagues/nba"), "nfl": ("28", "football/leagues/nfl"),
          "nhl": ("90", "hockey/leagues/nhl"), "mlb": ("10", "baseball/leagues/mlb")}
UA = {"User-Agent": "Mozilla/5.0 (compatible; shootaround-build)"}

def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (k + 1))
        except Exception: time.sleep(3 * (k + 1))
    return None

def births(sport):
    """name -> set of birth dates (YYYY-MM-DD) from our raw data; plus NFL name -> espn ids from nflverse."""
    B = collections.defaultdict(set); E = collections.defaultdict(set)
    if sport == "nba":
        for r in csv.DictReader(open(os.path.join(RAW, "bball-reference-datasets/Data/Player Career Info.csv"))):
            if r["birth_date"] not in ("", "NA"): B[r["player"]].add(r["birth_date"][:10])
    elif sport == "nfl":
        for y in range(1980, 2026):
            for r in csv.DictReader(open(os.path.join(RAW, f"nfl/roster_{y}.csv"))):
                if r["birth_date"] not in ("", "NA"): B[r["full_name"]].add(r["birth_date"][:10])
                if r.get("espn_id") not in (None, "", "NA"): E[(r["full_name"], r["birth_date"][:10])].add(str(int(float(r["espn_id"]))))
    elif sport == "nhl":
        for r in csv.DictReader(open(os.path.join(RAW, "nhl_NHL/data/skaters_bios.csv"))):
            if r["birthDate"]: B[r["skaterFullName"]].add(r["birthDate"][:10])
    else:
        for r in csv.DictReader(open(os.path.join(RAW, "mlb_People.csv"))):
            try: B[f'{r["nameFirst"]} {r["nameLast"]}'.strip()].add(f'{int(float(r["birthYear"])):04d}-{int(float(r["birthMonth"])):02d}-{int(float(r["birthDay"])):02d}')
            except ValueError: pass
    return B, E

def names_of(sport):
    D = json.load(open(os.path.join(SETS, f"{sport}-mix.json"))); H = json.load(open(os.path.join(SETS, f"hl-{sport}-mix.json")))
    s = {p["n"] for p in D["players"]} | {n for z in D["stack"] for n in z["n"]} | {x[k]["n"] for d in H["days"] for x in d for k in ("a", "b")}
    for L in D["golfLists"]["lists"].values(): s |= set(L["n"])
    return sorted(s)

def resolve(sport, name, dob, nfl_ids):
    lg, path = LEAGUE[sport]
    cands = list(nfl_ids)
    if not cands:
        r = get("https://site.web.api.espn.com/apis/search/v2?" + urllib.parse.urlencode({"query": name, "limit": 10}))
        for grp in (r or {}).get("results", []):
            if grp.get("type") != "player": continue
            for c in grp.get("contents", []):
                u = c.get("uid", "")
                if f"~l:{lg}~a:" in u: cands.append(u.split("~a:")[1])
    for a in cands[:4]:
        d = get(f"https://sports.core.api.espn.com/v2/sports/{path}/athletes/{a}")
        if d and (d.get("dateOfBirth") or "")[:10] == dob:
            return a if d.get("headshot") else None
    return None

def run(sport):
    f = os.path.join(OUT, f"{sport}.json"); done = json.load(open(f)) if os.path.exists(f) else {}
    B, E = births(sport)
    todo = []
    for n in names_of(sport):
        if n in done: continue
        b = B.get(n, set())
        if len(b) != 1: done[n] = None; continue            # unknown or shared by two people: no picture
        dob = next(iter(b))
        if dob < "1965": done[n] = None; continue           # ESPN has no headshots of older players
        todo.append((n, dob, E.get((n, dob), set())))
    print(sport, "to look up:", len(todo), flush=True)
    with cf.ThreadPoolExecutor(8) as ex:
        futs = {ex.submit(resolve, sport, n, dob, ids): n for n, dob, ids in todo}
        for k, fu in enumerate(cf.as_completed(futs)):
            done[futs[fu]] = fu.result()
            if k % 200 == 0: json.dump(done, open(f, "w")); print(f"  {sport} {k}/{len(todo)}", flush=True)
    json.dump(done, open(f, "w"))
    print(sport, "done:", sum(1 for v in done.values() if v), "with pictures of", len(done))

if __name__ == "__main__":
    for s in sys.argv[1:]: run(s)
