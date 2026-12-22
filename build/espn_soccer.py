"""Pick an ESPN club for each soccer Journey stop (logos linked from ESPN, nothing stored).

Reads raw-data/espn/soccer-teams-raw.json and soccer-team-cores.json (from get_espn_soccer.py). A club gets a logo only
when an ESPN search hit plays in the same country (ESPN's id slug starts with the league country, like "eng.") and every
word of our club name matches the ESPN name. Youth and reserve sides never borrow the first team's logo.
Writes D["logos"] = {"Club|Country": espn id} into sets/soccer.json.
"""
import json, os, re, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "..", "raw-data", "espn")
CC = {"eng": "England", "sco": "Scotland", "wal": "Wales", "esp": "Spain", "ita": "Italy", "fra": "France", "ger": "Germany",
      "ned": "Netherlands", "bra": "Brazil", "arg": "Argentina", "usa": "United States", "por": "Portugal", "bel": "Belgium",
      "uru": "Uruguay", "mex": "Mexico", "tur": "Türkiye", "col": "Colombia", "sui": "Switzerland", "jpn": "Japan", "rus": "Russia",
      "aut": "Austria", "gre": "Greece", "den": "Denmark", "ecu": "Ecuador", "chi": "Chile", "ven": "Venezuela", "cro": "Croatia",
      "ukr": "Ukraine", "crc": "Costa Rica", "par": "Paraguay", "swe": "Sweden", "aus": "Australia", "cze": "Czech Republic",
      "rou": "Romania", "rom": "Romania", "egy": "Egypt", "pol": "Poland", "mar": "Morocco", "qat": "Qatar", "nor": "Norway",
      "ksa": "Saudi Arabia", "kor": "South Korea", "chn": "China", "uae": "United Arab Emirates", "srb": "Serbia", "per": "Peru"}
SAME = {"Canada": {"United States"}, "Wales": {"England"}, "Monaco": {"France"}}   # MLS, English league, Ligue 1
ABBR = {"utd": "united", "man": "manchester", "atl": "atletico", "sheff": "sheffield", "wed": "wednesday", "vit": "vitoria",
        "nott": "nottingham", "psg": "paris", "s-pb": "petersburg", "pb": "petersburg", "r": "royal", "inter": "internazionale",
        "spurs": "tottenham", "wolves": "wolverhampton", "boro": "middlesbrough", "dep": "deportivo", "olymp": "olympique"}
ALIAS = {"PSG": "paris saint-germain", "Inter Milan": "internazionale", "Spurs": "tottenham", "Wolves": "wolverhampton wanderers",
         "Leverkusen": "bayer leverkusen", "Bayern": "bayern munich", "Dortmund": "borussia dortmund", "Gladbach": "borussia monchengladbach",
         "Zenit S-Pb": "zenit st petersburg", "Man Utd": "manchester united", "Man City": "manchester city", "Atlético Madrid": "atletico madrid",
         "Athletico-PR": "athletico paranaense", "Sporting": "sporting cp", "Betis": "real betis", "Celta de Vigo": "celta vigo"}
# checked by hand: the name alone would pick the wrong club (women's sides, Paris FC vs PSG) or ESPN's id has no country
OVERRIDE = {"Chicago|United States": "182", "Paris|France": "6851", "Charlotte|United States": "21300", "San Diego|United States": "22529",
            "New York|United States": "190"}
STOP = {"fc", "cf", "ac", "sc", "afc", "club", "de", "the", "cd", "ss", "calcio", "as", "1.", "fk", "sk", "if", "bk"}
YOUTH = re.compile(r"\b(u\d\d|ii|b|women|w|reserves?|youth|academy|juniors?)\b")

def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()
    return [t for t in re.split(r"[^a-z0-9-]+", s.replace(".", " ")) if t and t not in STOP]

def matches(ours, hit):
    mine = norm(ALIAS.get(ours, ours)); theirs = set(norm(" ".join(filter(None, (hit.get("displayName"), hit.get("shortDisplayName"), hit.get("location"), hit.get("name"))))))
    if not mine: return False
    if YOUTH.search(" ".join(norm(hit.get("displayName") or ""))) and not YOUTH.search(" ".join(mine)): return False
    return all(any(t.startswith(ABBR.get(w, w)) or t == w for t in theirs) for w in mine)

if __name__ == "__main__":
    R = json.load(open(os.path.join(RAW, "soccer-teams-raw.json"), encoding="utf-8"))
    C = json.load(open(os.path.join(RAW, "soccer-team-cores.json"), encoding="utf-8"))
    logos, review = {}, []
    for r in R:
        ok = {r["c"]} | SAME.get(r["c"], set())
        for h in r["hits"]:
            tid = h["uid"].split("~t:")[-1]; d = C.get(tid)
            if not d or not d.get("logo") or not d.get("slug"): continue
            if CC.get(d["slug"].split(".")[0]) not in ok: continue
            if matches(r["t"], d):
                logos[f'{r["t"]}|{r["c"]}'] = tid; review.append((r["t"], r["c"], d["displayName"], tid)); break
    for k, v in OVERRIDE.items():
        if k.split("|")[0] in {r["t"] for r in R}: logos[k] = v
    p = os.path.join(HERE, "sets", "soccer.json"); D = json.load(open(p, encoding="utf-8"))
    D["logos"] = logos
    json.dump(D, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    for x in review:
        if norm(x[0]) != norm(x[2]): print("  ", x)
    print(len(logos), "of", len(R), "clubs have an ESPN logo")
