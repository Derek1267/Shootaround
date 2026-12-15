# Shootaround: developer notes

How the site is put together and how the puzzle files are made. Players don't need any of this.

## Run your own copy

The site is plain HTML, CSS and JavaScript with JSON data files. There's no server or build step needed to play.

**Try it locally.** Run a small web server from the repo's root folder; opening `index.html` directly won't load the puzzles.

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

**Host it on GitHub Pages:**
1. Fork this repo.
2. Go to **Settings → Pages** and set **Source** to your main branch, root folder.
3. In `index.html`, update the two settings near the top of the script, plus the `og:` links in the `<head>`, to your username and repo:
   ```js
   const GITHUB_REPO = "your-name/Shootaround";                  // where "Report a problem" opens issues
   const SITE_URL = "https://your-name.github.io/Shootaround/";  // link added to shared results
   ```
4. Make sure **Issues** are switched on (Settings → General → Features).

### Files

| File | What it is |
|---|---|
| `index.html` | The whole site: layout, styles and game logic |
| `nba.json`, `nfl.json`, `nhl.json`, `mlb.json`, `soccer.json` | 500 days of Journey, Quads, Digits, Pinpoint and Stack per sport, plus the player lists for guessing and Pinpoint's career lists |
| `hl-nba.json`, `hl-nfl.json`, `hl-nhl.json`, `hl-mlb.json`, `hl-soccer.json` | 500 days of Flip per sport (5 questions a day) |
| `*-modern.json` | The same four kinds of file for the Modern era (a source for the merged set) |
| `*-mix.json` | The one set per sport the site loads: Modern, with older players mixed in (`merge_eras.py`) |
| `data/` | Split copies of the puzzle files that the site loads (made by `split.py`) |
| `play/<game>/` | Small pages with each game's own link preview; shared links point here and open the game |
| `logo.svg` | The logo, also used as the browser tab icon |
| `og.png` | Preview image for shared links |
| `icon-180.png` | Home-screen icon when someone adds the site to their phone |
| `docs/` | The summary graphic used in the README |
| `build/` | Scripts that generate and check the puzzle files |

## The puzzle schedule is fixed

Day 1 is **22 November 2026**. Each day's puzzles are stored in the JSON files, so everyone gets the same puzzle. **Don't regenerate the files once people are playing:** that would change every day's puzzle and reset everyone's progress for the day. The build scripts refuse to overwrite existing files unless you pass `--force`. After day 365 the puzzles loop back to day 1.

## Rebuilding the data

```bash
pip install -r build/requirements.txt
cd build
bash get_data.sh                     # downloads raw data into ../raw-data (~300 MB)
python3 build.py --force             # NBA: Journey, Quads, Digits (~10 min)
python3 build_sport.py nfl nhl mlb soccer --force
python3 hl_build.py nba nfl nhl mlb soccer --force   # Flip
for s in nba nfl nhl mlb soccer; do python3 golf_build.py $s; done              # Pinpoint
for s in nba nfl nhl mlb; do python3 golf_build.py $s --era modern; done
python3 stack_build.py nba nfl nhl mlb soccer nba-modern nfl-modern nhl-modern mlb-modern   # Stack (after Pinpoint: it uses Pinpoint's lists)
python3 verify.py && python3 verify_sport.py nfl nhl mlb && python3 verify_hl.py && python3 verify_golf.py && python3 verify_stack.py
```

**After any build, split the files for the site.** The site loads a small core file per set plus the 50-day chunk for today, so a first visit downloads about a third as much. Run this after every build or extend:

```bash
python3 split.py
```

**Adding more days.** `--extend` adds 135 days after the last published one for every game, using the most famous players not yet used anywhere; published days and practice rounds never change:

```bash
python3 build.py --extend && python3 build_sport.py nfl nhl mlb soccer --extend
SHOOTAROUND_HL_SRC=<folder with the pre-extend puzzle files> python3 hl_build.py nba nfl nhl mlb soccer --extend
```

**Practice rounds.** Each file also holds one medium practice puzzle per game, used only by the Practice button. It is not any day's answer. Add or refresh it without touching the daily puzzles (except the one day whose medium player becomes the practice answer, which gets the best unused player instead):

```bash
python3 build.py --practice && python3 build_sport.py nfl nhl mlb soccer --practice
python3 hl_build.py nba nfl nhl mlb soccer --practice
```

**Modern era files.** The same scripts build the Modern set (players whose career midpoint is 2010 or later) when `SHOOTAROUND_ERA=modern` is set. They write `nba-modern.json`, `hl-nba-modern.json` and so on, and never touch the All-time files:

```bash
export SHOOTAROUND_ERA=modern
python3 build.py --force && python3 build_sport.py nfl nhl mlb --force
python3 hl_build.py nba nfl nhl mlb --force
python3 verify.py && python3 verify_sport.py nfl nhl mlb soccer && python3 verify_hl.py
```

The checkers make sure that:
- every Quads player really fits their group, and each grid has exactly one solution;
- no group repeats;
- Journey routes match the data;
- Flip values match the career and season numbers, with no ties;
- every Pinpoint puzzle has one clear answer: the player at that rank with no tie, or the single player closest to the number, and no clue names him.

## How the puzzles are made

Every puzzle is generated from real data rather than written by hand:
- Players are ranked by a fame score (All-Star or Pro Bowl picks, awards, career totals, Hall of Fame), weighted toward recent careers.
- Early-week puzzles use the best-known players, and later days dig deeper.
- Quads grids are built from categories like teams, colleges, draft picks, awards, milestones, birthplaces, heights and names. A solver then checks that only one grouping works, and rejects grids where an unintended fifth group sneaks in.

## Known limits

- Soccer league numbers start in 2012–13, where the Transfermarkt dataset starts, so soccer has one puzzle set instead of Modern and All-time. Career paths come from transfer records and include loan spells; players whose transfer history has gaps are kept out of Journey.

- NFL covers drafted players since 1980, so undrafted players (for example Kurt Warner or Tony Romo) aren't included.
- NHL covers skaters only (no goalies) and has no award-based groups.
- Active players' numbers are a snapshot from the last data build and don't update during the season.
- Title counts credit a player when they finished that season on the championship team.

## Releasing

Run `python3 build/bump.py` before each push. It stamps a new build number into `index.html` and `version.json`; installed home-screen apps compare the two when opened and reload themselves if they are out of date.

## Rebuilding Quads from a given day

`python3 build/requads.py <sport> <KEEP>` (with `SHOOTAROUND_ERA=modern` for the modern set) keeps the first KEEP days exactly as published and rebuilds the rest with the current categories and variety rules (at most one team group and at most one college-or-draft group per grid). Then run `python3 build/split.py`.

## Pinpoint

`golf_build.py <sport> [--era modern] [--keep N]` writes Pinpoint into a set's main file: `golfLists` (the top 400 on each career list for the era), 500 daily puzzles and a practice puzzle. Days are random: about 60% are rank days ("Who is #50?") and 40% number days ("Who's closest to 20,000?"). Targets get harder through the week the same way as the other games, and a player isn't reused on the same list for 180 days (60 days for any list). `--keep N` keeps the first N days as published, so new puzzles can be added without changing ones people have played. Run `verify_golf.py`, then `split.py`.

Lists by sport: NBA points, rebounds, assists, threes, steals, blocks, games, minutes, free throws; NFL passing, rushing and receiving yards and TDs, receptions, completions, sacks, interceptions, solo tackles (players drafted since 1980); NHL points, goals, assists, games, power-play, short-handed and game-winning goals, PIM, plus-minus, shots; MLB home runs, hits, doubles, triples, RBI, runs, steals, wins, strikeouts, saves, shutouts, complete games; soccer league goals, assists, games and minutes since 2012–13, plus international caps and goals.

## Stack

`stack_build.py <set>… [--keep N]` writes Stack into each set's main file: one puzzle a day (five players and one of Pinpoint's career lists) plus a practice puzzle. Easy days pick from the top 40 of the list with players at least 10% apart, medium the top 100 (6% apart), hard the top 200 (3% apart). There are no ties, a list isn't used two days running, and a player isn't reused within 10 days. The order players are first shown in is shuffled, with at most one already in the right spot. Run `verify_stack.py`, then `split.py`.

## Fairness rules (Dec 14, 2026)

- Pinpoint's NBA, NHL and MLB lists are the real all-time lists, so "#2 in career games" is Robert Parish in either era; the era only decides who the answer can be. NFL (draft picks since 1980) and soccer (since 2012–13) can't make true all-time lists, so they only get "closest to" days and their lists say what they cover. `verify_golf.py` spot-checks real all-time ranks (Parish #2 in games, Ruth #3 in home runs, Gretzky #1 in points).
- Quads has no position groups where positions are fuzzy: no NBA Centers (the data lists John Collins as F and Al Horford as C-F), no NFL linebackers or defensive ends, no MLB fielding positions, and soccer keeps only Goalkeepers. Grids from Dec 14 on were rebuilt (`requads.py <sport> 22`); the replaced ones are in `build/reserve/quads-before-2026-12-14.json`. The checkers skip already-played days that use a retired link.

## One set per sport (Dec 14, 2026)

The site no longer has a Modern / All-time switch. For NBA, NFL, NHL and MLB it loads `<sport>-mix.json`: mostly modern players, with older players about 15% of the time. Both eras are still built as before and act as sources. Saves keep the old Modern storage keys, so streaks carry over.

```bash
python3 merge_eras.py --keep 23                         # Journey, Digits, Quads, Flip from the two eras
for s in nba nfl nhl mlb; do python3 golf_build.py $s --era mix --keep 23; done
python3 stack_build.py nba-mix nfl-mix nhl-mix mlb-mix --keep 23
python3 merge_eras.py --finish                          # played Pinpoint/Stack days keep the lists they were played on
SHOOTAROUND_ERA=all SHOOTAROUND_FILE=../nba-mix.json python3 verify.py
SHOOTAROUND_ERA=all SHOOTAROUND_FILE='../{sport}-mix.json' python3 verify_sport.py nfl nhl mlb
python3 verify_golf.py && python3 verify_stack.py && python3 split.py      # split.py only writes soccer and the -mix sets
```

Days 1–23 are exactly the Modern puzzles. If a Quads check finds a merged grid with a second answer, re-run with `--swap-quads "nba:78,145"` (1-based days) to use the All-time grid on those days.
