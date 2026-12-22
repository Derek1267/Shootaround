"""Fill in the country for soccer clubs the source data left blank (lower leagues, youth sides, clubs outside the
big leagues), so every Journey stop shows where the club is (Derek, Dec 21 2026: "Notts County" had no country).
Also: Canadian MLS clubs are in Canada, and "Korea, South" reads as "South Korea".

    python3 soccer_countries.py      # edits sets/soccer.json in place, then run split.py
Clubs whose short name could be two clubs (Racing, Nacional, Red Star...) were checked against each player's career.
"""
import json, os, sys

C = {
 "1860 Munich": "Germany", "A. Vienna Res.": "Austria", "AAS Sarcelles": "France", "AD Alcorcón": "Spain", "AD Parla": "Spain",
 "AGOVV": "Netherlands", "AKA Kapfenberg": "Austria", "AM Football": "Morocco", "ASPTT Jugend": "France", "ASSP Jugend": "France",
 "ASWH Jugend": "Netherlands", "Acad. Tolimense": "Colombia", "Admira Wacker": "Austria", "Agrykola Warszawa": "Poland",
 "Aktobe": "Kazakhstan", "Al-Ain": "United Arab Emirates", "Al-Arabi": "Qatar", "Al-Duhail": "Qatar", "Al-Gharafa": "Qatar",
 "Al-Nasr": "United Arab Emirates", "Al-Rayyan": "Qatar", "Al-Sadd": "Qatar", "Al-Sailiya": "Qatar", "Al-Wahda": "United Arab Emirates",
 "Albacete": "Spain", "AlbinoLeffe Y.": "Italy", "Alfortville": "France", "Alfreton": "England", "Aliaga FK": "Türkiye",
 "Alta Lisboa S15": "Portugal", "Altinordu": "Türkiye", "América": "Colombia", "América Coapa": "Mexico", "América-MG": "Brazil",   # blank América = América de Cali (Duván Zapata); Club América already says Mexico
 "Apol. Limassol": "Cyprus", "Aragua": "Venezuela", "Arles-Avignon": "France", "Arsenal Sarandí": "Argentina", "Ascoli": "Italy",
 "Asti Giovanili": "Italy", "Atl. Levante": "Spain", "Atl. Malagueño": "Spain", "Atlético Nacional": "Colombia", "Avellino": "Italy",
 "BJ Guoan": "China", "BMSF Jugend": "France", "BSK Borca": "Serbia", "Badalona You": "Spain", "Bari": "Italy", "Barnsley": "England",
 "Barranquilla": "Colombia", "Barreirense J": "Portugal", "Barueri": "Brazil", "Bastia Jugend": "France", "Bath City": "England",
 "Bella Vista": "Uruguay", "Bellaria IM": "Italy", "BellariaBerretti": "Italy", "Birmingham": "England", "Blackburn": "England",
 "Blackpool": "England", "Boavista CJ": "Portugal", "Boavista Y19": "Portugal", "Bolton": "England", "Boston River": "Uruguay",
 "Boulogne": "France", "Bourges Jugend": "France", "Bourgoin Jugend": "France", "Bouzas": "Spain", "Bradford": "England",
 "Bristol City": "England", "Bunyodkor": "Uzbekistan", "Burton Albion": "England", "Bury": "England", "C. Buan ES": "South Korea",
 "CA Atalaya": "Argentina", "CA Osasuna Yout": "Spain", "CSV '28": "Netherlands", "Cadetes": "Argentina", "Caluire": "France",
 "Canaletto": "Italy", "Carlisle United": "England", "Castellammare": "Italy", "Central Español": "Uruguay", "Cerro Porteño": "Paraguay",
 "Charlton": "England", "Cheltenham": "England", "Cherkashchyna": "Ukraine", "Chiapas": "Mexico", "Cittadella": "Italy",
 "Club NXT": "Belgium", "Cobreloa": "Chile", "Colchester Utd.": "England", "Colo-Colo": "Chile", "Coton Sport": "Cameroon",
 "Coventry": "England", "Crepy en Valois": "France", "Crewe Alexandra": "England", "DETO": "Netherlands", "DL Pro": "China",
 "Danubio": "Uruguay", "Darlington": "England", "Defensor": "Uruguay", "Delta Warszawa": "Poland", "Dep. Aragón": "Spain",
 "Deportivo Cali": "Colombia", "Derby": "England", "Diambars": "Senegal", "Dinamo Batumi": "Georgia", "Dinamo Tbilisi": "Georgia",
 "Don Bosco Asti": "Italy", "Dongbuk MS": "South Korea", "Dragon Force F.": "Portugal", "Drancy Jugend": "France",
 "Duchère Jugend": "France", "Dynamo Dresden": "Germany", "Dynamo-2 Kyiv": "Ukraine", "Ebelsberg J.": "Austria",
 "Eendracht Aalst": "Belgium", "El Mokawloon": "Egypt", "Envigado": "Colombia", "Estrela A. F": "Portugal", "Etoile Filante": "Togo",
 "Exeter City": "England", "FAC": "Austria", "FSV Frankfurt": "Germany", "FUS Rabat": "Morocco", "Feuerbach Jug.": "Germany",
 "Fleetwood": "England", "Fréjus Jugend": "France", "Fuenlabrada": "Spain", "Funda UAM": "Venezuela", "Fátima": "Portugal",
 "GD Ribeirão": "Portugal", "GIF Sundsvall": "Sweden", "GO Audax": "Brazil", "Gimnàstic de Ta": "Spain", "Grenoble": "France",
 "Grosseto": "Italy", "Génération Foot": "Senegal", "Halifax Town": "England", "Hereford Utd.": "England", "Hig. Fukuoka HS": "Japan",
 "Higashiyama HS": "Japan", "Horadada": "Spain", "Hrv Dragovoljac": "Croatia", "Hupyeong MS": "South Korea", "Hörsholm": "Denmark",
 "Ind. Yumbo": "Colombia", "Indep. Medellín": "Colombia", "Independiente": "Ecuador", "Infesta For.": "Portugal",
 "Inter Zapresic": "Croatia", "Istres": "France", "JMG Bamako": "Mali", "JS Ajaccio For.": "France", "Jugend 07": "Germany",
 "Jura Sud": "France", "KF Kurda": "Kosovo", "KF Teuta": "Albania", "KS Besa": "Albania", "KSV Roeselare": "Belgium",
 "Kapfenberg": "Austria", "Karlsruher": "Germany", "Kettering": "England", "Kolubara": "Serbia", "L. Dzierzoniow": "Poland",
 "LB Châteauroux": "France", "LDU Quito": "Ecuador", "Le Mans": "France", "Leiria": "Portugal", "Leyton Orient": "England",
 "Liefering": "Austria", "Lincoln City": "England", "Liria": "Kosovo", "Lombardia uno": "Italy", "Lommel SK": "Belgium",
 "Lumezzane": "Italy", "Lüttich Jugend": "Belgium", "MC Algiers": "Algeria", "MFK Kosice": "Slovakia", "MK Dons": "England",
 "MSK Zilina": "Slovakia", "Maldonado": "Uruguay", "Mallorca Yo": "Spain", "Marbella": "Spain", "Marrazes For.": "Portugal",
 "Mash'al": "Uzbekistan", "Mauaense": "Brazil", "Medskogsbron": "Sweden", "Meiji Uni": "Japan", "Millonarios": "Colombia",
 "Millwall": "England", "Minerven": "Venezuela", "Mirandés": "Spain", "Monolit": "Ukraine", "Montpellier For": "France",
 "NEO": "Netherlands", "NEO Jeugd": "Netherlands", "NK Olimpija": "Slovenia", "NK Omladinac": "Croatia", "NK Ponikve": "Croatia",
 "NK Radnik": "Croatia", "NK Tresnjevka": "Croatia", "NK Vinjani": "Croatia", "Nacional": "Uruguay", "Nath Boys": "Nigeria",
 "Newport County": "Wales", "Northampton": "England", "Notts County": "England", "Novara": "Italy", "Optimum Sport": "Czech Republic",
 "Orléans": "France", "Orléans Jugend": "France", "Ottawa ISC": "Canada", "Oxford United": "England", "PA Classics": "United States",
 "PEJ - AD": "Portugal", "Padova": "Italy", "Paradou": "Algeria", "Pau FC Jugend": "France", "Paulínia-SP": "Brazil", "Pavia": "Italy",
 "Pergolettese": "Italy", "Perugia": "Italy", "Pestinhas Form.": "Portugal", "Peñarol": "Uruguay", "Pforzheim Jug.": "Germany",
 "Phoenix Acad.": "Jamaica", "Pl.Vallée": "France", "Portimonense 15": "Portugal", "Portimonense Yt": "Portugal",
 "Prespa Birlik": "Sweden", "Preston": "England", "Progresso Gio.": "Italy", "Pyunik Yerevan": "Armenia", "Queen's Park": "Scotland",
 "Quimper": "France", "RCPF Jugend": "France", "RE Virton": "Belgium", "RNK Split": "Croatia", "RS Futebol": "Brazil",
 "Rabotnicki": "North Macedonia", "Racing": "Spain", "Rayo Cantabria": "Spain", "Real": "Mali", "Real Formação": "Portugal",
 "Real Oviedo You": "Spain", "Real SC U155": "Portugal", "Real Sociedad Y": "Spain", "Recr. Huelva": "Spain", "Recre Granada": "Spain",
 "Red Star": "France", "Reggina": "Italy", "Rennes Jugend": "France", "Rentistas": "Uruguay", "Right to Dream": "Ghana",
 "Rio Preto-SP": "Brazil", "Rot Weiss Ahlen": "Germany", "Rotherham": "England", "Rouen Jugend": "France", "Rozwój Katowice": "Poland",
 "Rustavi": "Georgia", "SH Port": "China", "SH Shenhua": "China", "SM Caen Jugend": "France", "SR Saint-Dié": "France",
 "SU Agen Jugend": "France", "Sacavenense S15": "Portugal", "Sacavenense S17": "Portugal", "Sagan Tosu": "Japan",
 "Saint-Denis": "France", "Saint-Priest": "France", "Salernitana You": "Italy", "Salgueiros Y": "Portugal", "Salgueiros Y15": "Portugal",
 "Salitas": "Burkina Faso", "Sambonifacese": "Italy", "San Isidro You.": "Spain", "Saprissa": "Costa Rica", "Saprissa Juv.": "Costa Rica",
 "Shabab Al-Ahli": "United Arab Emirates", "Shakhtar 3": "Ukraine", "Sharjah": "United Arab Emirates", "Sheff Wed": "England",
 "Shrewsbury": "England", "Silesia Lubomia": "Poland", "Sligo Rovers": "Ireland", "Solidarité": "Guadeloupe",
 "Southampton Aca": "England", "St. Catherines": "Ireland", "Stade Lavallois": "France", "Stade Poitevin": "France",
 "Stalybridge": "England", "Stella Club": "Ivory Coast", "Stocksbridge": "England", "Suresnes": "France", "Swindon Town": "England",
 "TJ Tianhai": "China", "TPS": "Finland", "Tamworth": "England", "Teleoptik": "Serbia", "Tenerife": "Spain", "Tenerife You": "Spain",
 "Ternana": "Italy", "Tonnerre": "Cameroon", "Tooting & Mitcham": "England", "Tours": "France", "Trencin": "Slovakia",
 "Troyes For.": "France", "Táchira": "Venezuela", "UC AlbinoLeffe": "Italy", "Ult. Strikers": "Nigeria", "Umm Salal": "Qatar",
 "Usti nad Labem": "Czech Republic", "Vaduz": "Liechtenstein", "Valencia CF You": "Spain", "Valur": "Iceland", "Vannes": "France",
 "Vaulx-en-Vel": "France", "Vecindario You.": "Spain", "ViOn": "Slovakia", "Vianense For.": "Portugal", "Viktoria Zizkov": "Czech Republic",
 "Villeurbanne EL": "France", "Vozdovac": "Serbia", "Vushtrria": "Kosovo", "WDS '19 Jeugd": "Netherlands", "WSP Wodzislaw": "Poland",
 "Wadi Degla": "Egypt", "Waikato": "New Zealand", "Weston-super-M.": "England", "Whitecaps 2": "Canada", "Whitecaps Acad.": "Canada",
 "Wil 1900": "Switzerland", "Wycombe": "England", "Wydad": "Morocco", "Yukminkwan MS": "South Korea", "Zamora": "Venezuela",
 "Zaria Balti": "Moldova", "Zeljeznicar": "Bosnia and Herzegovina", "Znicz Pruszkow": "Poland", "Zrinjski Mostar": "Bosnia and Herzegovina",
 "Åbo IFK": "Finland", "Évreux Jugend": "France", "Újpest": "Hungary",
}
FIX = {"Vancouver": "Canada", "Toronto": "Canada", "Montréal": "Canada", "CF Montréal": "Canada",   # MLS clubs in Canada
       "Swansea": "Wales", "Cardiff": "Wales", "Newport County": "Wales", "Wrexham": "Wales", "Monaco": "Monaco"}   # where the club is, not whose league it plays in
RENAME = {"Korea, South": "South Korea"}

def fix_path(path, missing):
    for s in path:
        if s.get("c") in RENAME: s["c"] = RENAME[s["c"]]
        if s["t"] in FIX: s["c"] = FIX[s["t"]]
        elif not s.get("c"):
            if s["t"] in C: s["c"] = C[s["t"]]
            else: missing.add(s["t"])

if __name__ == "__main__":
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sets", "soccer.json")
    D = json.load(open(p, encoding="utf-8")); missing = set()
    for z in D["journeyman"] + [D["practice"]["journeyman"]]: fix_path(z["path"], missing)
    json.dump(D, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("clubs still without a country:", sorted(missing) or "none")
    sys.exit(1 if missing else 0)
