"""Split each puzzle set into a small core file plus 50-day chunks, so the site only downloads
today's block on first visit (the full files stay as the source of truth for the build tools).

  data/<set>.core.json   spec, players, practice rounds, day count
  data/<set>.d<k>.json   days k*50 .. k*50+49 of Journey, Quads, Digits, Flip and Golf (Golf's career lists live in the core)

Run after any build:  python3 split.py
"""
import json, os, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "sets"); OUT = os.path.join(HERE, "..", "data")
CHUNK = 50
os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, "*.json")): os.remove(f)
sets = [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "*.json")) if not os.path.basename(p).startswith("hl-") and os.path.exists(os.path.join(ROOT, "hl-" + os.path.basename(p)))]
# the site loads one set per sport: soccer, and the merged <sport>-mix sets (merge_eras.py); the era sets are only sources
sets = [x for x in sets if x == "soccer" or x.endswith("-mix")]
dump = lambda obj, name: json.dump(obj, open(os.path.join(OUT, name), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
for s in sorted(sets):
    D = json.load(open(os.path.join(ROOT, f"{s}.json"), encoding="utf-8"))
    H = json.load(open(os.path.join(ROOT, f"hl-{s}.json"), encoding="utf-8"))
    n = len(D["journeyman"])
    assert len(D["statline"]) == n == len(D["knecht"]) == len(H["days"]) == len(D["golf"]) == len(D["stack"]), s
    core = {k: v for k, v in D.items() if k not in ("journeyman", "statline", "knecht", "golf", "stack")}
    core.update(n=n, chunk=CHUNK, hlPractice=H.get("practice"))
    dump(core, f"{s}.core.json")
    for k in range(0, n, CHUNK):
        dump({"start": k, "journeyman": D["journeyman"][k:k + CHUNK], "statline": D["statline"][k:k + CHUNK],
              "knecht": D["knecht"][k:k + CHUNK], "hl": H["days"][k:k + CHUNK], "golf": D["golf"][k:k + CHUNK], "stack": D["stack"][k:k + CHUNK]}, f"{s}.d{k // CHUNK}.json")
    print(f"{s}: core {os.path.getsize(os.path.join(OUT, s + '.core.json')) // 1024} KB, {-(-n // CHUNK)} chunks")
# more names to guess (more_players.py): copied as they are, loaded after the puzzles
import shutil
for f in glob.glob(os.path.join(ROOT, "*.more.json")):
    shutil.copy(f, os.path.join(OUT, os.path.basename(f)))
    print(os.path.basename(f), "copied")
