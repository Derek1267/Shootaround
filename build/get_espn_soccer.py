"""Match soccer clubs (Journey stops) and players to ESPN ids, for logos and headshots linked from ESPN.

    python3 get_espn_soccer.py teams     # -> raw-data/espn/soccer-teams-raw.json (every ESPN search hit, for review)
    python3 get_espn_soccer.py players   # -> raw-data/espn/soccer.json {name: id}, exact birthday matches only
A club only gets a logo when ESPN's club plays in a league of the same country and the names agree (espn_soccer.py).
"""
import json, os, sys, time, urllib.parse, urllib.request, concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "raw-data", "espn"); os.makedirs(RAW, exist_ok=True)
D = json.load(open(os.path.join(HERE, "sets", "soccer.json"), encoding="utf-8"))

def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
                return json.load(r)
        except Exception:
            time.sleep(1 + k)
    return None

def search(q, kind):
    d = get("https://site.web.api.espn.com/apis/search/v2?" + urllib.parse.urlencode({"query": q, "limit": 10, "type": kind})) or {}
    out = []
    for r in d.get("results", []):
        for c in r.get("contents", []):
            if c.get("sport") == "soccer" and c.get("uid", "").startswith("s:600~"):
                out.append({"name": c.get("displayName"), "uid": c["uid"], "league": c.get("subtitle"), "img": bool(c.get("image"))})
    return out

if sys.argv[1] == "teams":
    clubs = sorted({(s["t"], s.get("c", "")) for z in D["journeyman"] + [D["practice"]["journeyman"]] for s in z["path"]})
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda tc: search(tc[0], "team"), clubs))
    json.dump([{"t": t, "c": c, "hits": h} for (t, c), h in zip(clubs, res)], open(os.path.join(RAW, "soccer-teams-raw.json"), "w"), ensure_ascii=False, indent=0)
    print(len(clubs), "clubs searched")

def core_team(tid):
    return get(f"https://sports.core.api.espn.com/v2/sports/soccer/teams/{tid}")

if sys.argv[1] == "cores":      # details (slug = league country, logos) for every candidate club
    R = json.load(open(os.path.join(RAW, "soccer-teams-raw.json"), encoding="utf-8"))
    ids = sorted({h["uid"].split("~t:")[1] for r in R for h in r["hits"] if "~t:" in h["uid"]}, key=int)
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(core_team, ids))
    out = {i: ({k: d.get(k) for k in ("slug", "displayName", "shortDisplayName", "location", "name", "abbreviation", "isActive")}
               | {"logo": bool(d.get("logos"))}) for i, d in zip(ids, res) if d}
    json.dump(out, open(os.path.join(RAW, "soccer-team-cores.json"), "w"), ensure_ascii=False, indent=0)
    print(len(out), "of", len(ids), "team details")
