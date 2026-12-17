"""Download jersey-number histories for Quads' "Wore No. X" links into ../raw-data/jerseys/<sport>.json.

  nba   Basketball-Reference player pages (uniform numbers by team and season), for the best-known players
  nhl   NHL.com team rosters for every team and season in the data
  mlb   MLB Stats API team rosters (numbers are on record from the late 1990s)

Output: {player id: {season: [numbers]}} using the ids and season years of the build data. Re-running only fetches
what is missing. NFL needs no download: nflverse rosters already carry numbers.

    python3 get_jerseys.py nba [N]      # N best-known players (default 800); polite: about one page every 3.5 s
    python3 get_jerseys.py nhl | mlb
"""
import os, sys, json, re, time, csv, collections, urllib.request, html as H
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("SHOOTAROUND_RAW", os.path.join(HERE, "..", "raw-data"))
OUT = os.path.join(RAW, "jerseys"); os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (compatible; shootaround-build)"}

def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r: return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.code == 429: time.sleep(90 * (k + 1)); continue
            time.sleep(5)
        except Exception: time.sleep(5)
    return None

def store(sport):
    f = os.path.join(OUT, f"{sport}.json")
    return f, (json.load(open(f)) if os.path.exists(f) else {})

def nba(n):
    sys.path.insert(0, HERE)
    from common import load, per_game
    P = load()
    rec = lambda to: 1.0 if to >= 2016 else .85 if to >= 2010 else .7 if to >= 2004 else .55 if to >= 1998 else .42 if to >= 1992 else .3
    fame = lambda p: (p["allstar"]*4 + p["allnba"]*2 + per_game(p)["ppg"] + per_game(p)["g"]/100 + len(p["awards"])*4 + p["hof"]*6 + p["rings"]) * rec(p["to"])
    fame_all = lambda p: (p["allstar"]*4 + p["allnba"]*2 + per_game(p)["ppg"] + per_game(p)["g"]/100 + len(p["awards"])*4 + p["hof"]*6 + p["rings"])
    pool = [p for p in P.values() if p["from"] >= 1980]
    # the best-known players today, plus the best-known of all time (older players come up in the mixed set too)
    ids = [p["id"] for p in sorted(pool, key=fame, reverse=True)[:n]]
    ids += [p["id"] for p in sorted(pool, key=fame_all, reverse=True)[:n // 2] if p["id"] not in ids]
    teams = {r["team"].replace("*", "") for r in csv.DictReader(open(os.path.join(RAW, "bball-reference-datasets/Data/Team Abbrev.csv"))) if r["lg"] == "NBA"}
    f, D = store("nba")
    todo = [i for i in ids if i not in D]
    print(f"NBA: {len(ids)} players, {len(todo)} to fetch", flush=True)
    for k, pid in enumerate(todo):
        page = get(f"https://www.basketball-reference.com/players/{pid[0]}/{pid}.html")
        out = {}
        if page:
            i = page.find('class="uni_holder'); j = page.find("</div>", i)
            for tip, num in re.findall(r'data-tip="([^"]+)".*?<text[^>]*>([^<]+)</text>', page[i:j], re.S):
                tip = H.unescape(tip); m = re.match(r"(.+), (\d{4})(?:-(\d{4}))?$", tip)
                if not m or m.group(1) not in teams: continue            # high school, college, Olympics, ABA
                for y in range(int(m.group(2)), int(m.group(3) or m.group(2)) + 1):
                    out.setdefault(str(y), []).append(num.strip())
            D[pid] = {y: sorted(set(v)) for y, v in out.items()}
        else:
            print("  no page", pid, flush=True)
        if k % 25 == 0:
            json.dump(D, open(f, "w")); print(f"  {k}/{len(todo)}", flush=True)
        time.sleep(3.5)
    json.dump(D, open(f, "w")); print("NBA done", len(D))

def nhl():
    pairs = set()
    for r in csv.DictReader(open(os.path.join(RAW, "nhl_NHL/data/skaters_by_season_summary.csv"))):
        for t in (r["teamAbbrevs"] or "").split(","):
            if t: pairs.add((t.strip(), r["seasonId"]))
    f, D = store("nhl"); done = set(tuple(x) for x in D.pop("_done", []))
    todo = sorted(pairs - done)
    print(f"NHL: {len(pairs)} team-seasons, {len(todo)} to fetch", flush=True)
    for k, (t, s) in enumerate(todo):
        txt = get(f"https://api-web.nhle.com/v1/roster/{t}/{s}")
        if txt:
            R = json.loads(txt); y = str(int(s[4:]))
            for grp in ("forwards", "defensemen", "goalies"):
                for p in R.get(grp, []):
                    v = D.setdefault(str(p["id"]), {}).setdefault(y, [])
                    n = str(p.get("sweaterNumber", "?"))
                    if n not in v: v.append(n)
            done.add((t, s))
        else:
            print("  missing", t, s, flush=True)
        if k % 50 == 0:
            json.dump(dict(D, _done=sorted(done)), open(f, "w")); print(f"  {k}/{len(todo)}", flush=True)
        time.sleep(0.25)
    json.dump(dict(D, _done=sorted(done)), open(f, "w")); print("NHL done", len(D))

def mlb():
    f, D = store("mlb"); meta = D.pop("_people", {}); done = set(D.pop("_done", []))
    teams = json.loads(get("https://statsapi.mlb.com/api/v1/teams?sportId=1&season=2025"))["teams"]
    ids = {t["id"] for t in teams}
    for y in range(1975, 2026):
        for t in json.loads(get(f"https://statsapi.mlb.com/api/v1/teams?sportId=1&season={y}"))["teams"]: ids.add(t["id"])
    for y in range(1975, 2026):
        for tid in sorted(ids):
            key = f"{tid}:{y}"
            if key in done: continue
            txt = get(f"https://statsapi.mlb.com/api/v1/teams/{tid}/roster?season={y}&rosterType=fullSeason")
            if txt is None: done.add(key); continue
            for r in json.loads(txt).get("roster", []):
                pid = str(r["person"]["id"]); n = r.get("jerseyNumber") or "?"
                v = D.setdefault(pid, {}).setdefault(str(y), [])
                if n not in v: v.append(n)
                meta.setdefault(pid, r["person"]["fullName"])
            done.add(key); time.sleep(0.15)
        json.dump(dict(D, _people=meta, _done=sorted(done)), open(f, "w")); print("  MLB", y, len(D), flush=True)
    # birth dates, to match Lahman players by name and birthday
    need = [p for p in meta if not isinstance(meta[p], dict)]
    for i in range(0, len(need), 150):
        txt = get("https://statsapi.mlb.com/api/v1/people?personIds=" + ",".join(need[i:i + 150]))
        for p in json.loads(txt)["people"]:
            meta[str(p["id"])] = {"n": p["fullName"], "b": p.get("birthDate"), "debut": p.get("mlbDebutDate")}
    json.dump(dict(D, _people=meta, _done=sorted(done)), open(f, "w")); print("MLB done", len(D))

if __name__ == "__main__":
    s = sys.argv[1]
    nba(int(sys.argv[2]) if len(sys.argv) > 2 else 800) if s == "nba" else nhl() if s == "nhl" else mlb()
