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
| `data/` | The puzzle files the site loads, split into a small core file plus 50-day chunks (made by `split.py`) |
| `build/sets/` | The full puzzle files the build scripts write and `split.py` reads. The site never loads them |
| `build/sets/<sport>.json`, `<sport>-modern.json` | 500 days of Journey, Quads, Digits, Pinpoint and Stack for the All-time and Modern pools (sources for the merged set) |
| `build/sets/<sport>-mix.json`, `soccer.json` | The one set per sport that goes to the site: Modern, with older players mixed in (`merge_eras.py`) |
| `build/sets/hl-*.json` | Flip (5 questions a day), same naming |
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

A grid never has two team groups (Dec 17, 2026).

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
SHOOTAROUND_ERA=all SHOOTAROUND_FILE=sets/nba-mix.json python3 verify.py
SHOOTAROUND_ERA=all SHOOTAROUND_FILE='sets/{sport}-mix.json' python3 verify_sport.py nfl nhl mlb
python3 verify_golf.py && python3 verify_stack.py && python3 split.py      # split.py only writes soccer and the -mix sets
```

Days 1–23 are exactly the Modern puzzles. If a Quads check finds a merged grid with a second answer, re-run with `--swap-quads "nba:78,145"` (1-based days) to use the All-time grid on those days.

## Jersey numbers and Quads tuning (Dec 17, 2026)

- **"Wore No. 12" groups.** `get_jerseys.py nba|nhl|mlb` downloads number histories into `raw-data/jerseys/` (Basketball-Reference player pages, NHL.com team rosters, the MLB Stats API; NFL numbers come with the nflverse rosters). A jersey group only shows well-known players (Hall of Famers, 4+ All-Star or Pro Bowl picks, 2+ All-NBA or All-Pro, or the 125 best known in the pool) who wore that number in most of their seasons. Every player on a board with a jersey group must have his number on record for every season, and for NFL, NHL and MLB (one roster row per season, which can miss a mid-season switch) must never have changed numbers. So no one else on the board could have worn it.
- **No more two-team grids**, in any sport.
- Quads days from Dec 20 (day 29) on were rebuilt in both eras (`requads.py <sport> 28`) and carried into the merged sets with `requads_mix.py <folder with the old sets> 28 nba nfl nhl mlb`, which keeps each day's era. Days whose grid failed the All-time checkers used the other era's grid (`--swap`, the days found by the checkers). Then `requads_spares.py <sport>` replaced any day that still failed, repeated a group, or brought a jersey number back too soon (same number within 45 days or more than 3 times, more than two of the same players, or any two jersey grids within four days) with an unused rebuilt grid. Days 1–28 are unchanged.
- Journey fixes from the same check: NFL day 32 is now Jerry Rice (Quinnen Williams' route was wrong), and three NBA routes gained their 2026–27 team (Gabe Vincent, Caris LeVert, Max Strus).
- The NBA number data covers the 476 best-known players (`get_jerseys.py nba` was stopped there so the build and the checkers read the same file). Players without numbers on record just can't appear on a board with a jersey group.

## ESPN headshots and team logos (Dec 17, 2026)

Pictures are linked straight from ESPN's image server; the repo stores none.

- Headshots: `https://a.espncdn.com/i/headshots/<sport>/players/full/<id>.png`. The ids live in `D.espn` (`{name: id}`) in each `<sport>-mix` set, so they end up in `data/<sport>-mix.core.json`.
  - `python3 get_espn.py nba nfl nhl mlb` matches names to ESPN ids (players born 1965 or later; NFL uses nflverse's `espn_id`, the rest use ESPN search). A match needs the same league and the exact birthday, and only ids where ESPN has a photo are kept. Output: `raw-data/espn/<sport>.json` (gitignored).
  - `python3 espn_ids.py` writes them into the sets, then `python3 split.py`.
  - Run `espn_ids.py` again after any rebuild of a `-mix` set, or the ids are lost.
- Team logos: `https://a.espncdn.com/i/teamlogos/<sport>/500/<abbr>.png` (and `500-dark` in dark mode). The `LOGOS` map in `index.html` covers today's franchises; old names go through `RENAMES`.
- Where they show: team logos on Journey stops (not on Quads groups: Derek found it looked odd); headshots in Journey and Digits guess rows, on Flip cards, in Stack rows and next to the answer in the result card. Answers are never shown before the puzzle is over.
- No picture (older players, Soccer, a 404): initials or the team colour dot show in the same fixed-size box, so nothing moves.

## Word-play Quads links (Dec 19, 2026)

Derek saw "First name Jalen" too often and asked for more creative name links. `build/wordplay.py` adds: Food in their name, An animal in their name, Last name is a colour, First and last name start with the same letter, Only one vowel in the whole name, Double letters in both names, Full name has 9 letters or fewer.
- Each link has a `near` set (a food or animal word hidden in a longer name, sound-alikes like Coffey, names with a Y for the one-vowel link, suffixes and 10-letter names for the short one). The generator and checkers keep near players off any board that uses the link.
- Word play and "First/Last name X" count as one kind (at most one per grid). First/last name links are rarer (weight 0.45) and each one waits 60 days before coming back.
- Quads days from Dec 22 (day 31) on were rebuilt (`requads.py <sport> 30` for both eras, `requads_mix.py <old sets> 30 nba nfl nhl mlb`, `requads_spares.py <sport> 30`). The replaced grids are kept in `build/reserve/quads-before-2026-12-19.json`. Soccer wasn't rebuilt (its raw data host isn't reachable from the build machine).

## Soccer countries, logos and more names (Dec 2026)
- `soccer_countries.py`: fills the country of every soccer club (Vancouver and Toronto are Canada, Welsh clubs are Wales). Run it after any soccer rebuild.
- `get_espn_soccer.py teams` then `get_espn_soccer.py cores` downloads ESPN's club list to raw-data/espn; `espn_soccer.py` matches clubs and writes `logos` into sets/soccer.json. Re-run it after any soccer rebuild. ESPN has almost no soccer player photos, so soccer shows club logos only.
- `more_players.py`: writes sets/<sport>-mix.more.json, extra players people can type as guesses (never answers). split.py copies them to data/, and the page loads them after the puzzle.

## More creative Quads links (Dec 22, 2026)
`funcats.py` adds links on top of the old catalog (teams, colleges, awards, milestones, word play), in every sport:
- **Computed from season data:** league leaders (scoring, rebounds, assists, steals, blocks; NHL goals and Art Ross; MLB home run and batting titles), huge single seasons (30 ppg, 10 apg, 15 rpg, 300 threes, 50-40-90; 50 goals, 100 points; 50 homers, 40-40, 200 hits, 20 wins, 300 strikeouts, 50 saves), titles won alongside a star (Jordan, Kobe, Duncan, LeBron, Curry; Brady, Montana, Mahomes, Peyton; Gretzky, Lemieux, Crosby, Yzerman, Sakic; Jeter, Ortiz, Posey), players who crossed a rivalry (Lakers and Celtics, Yankees and Red Sox, Leafs and Habs, Arsenal and Spurs...), NBA players who never played for the team that drafted them, NFL HBCU alumni.
- **Hand-made lists of well-known facts:** Finals MVP, dunk and three-point contest winners, later NBA head coaches, signature shoes, straight from high school; NFL MVP, Super Bowl MVP, Super Bowl-winning QBs, Heisman winners, 2,000-yard rushers, 5,000-yard passers; Cup-winning captains; perfect games; Ballon d'Or, World Cup winners, Premier League Golden Boot.
- **Families:** a brother or dad in the same league.
- **NBA birthplaces** (Canada, France, former Yugoslavia, Africa, Australia/NZ) from ESPN (`get_espn_birth.py` -> raw-data/espn/nba-birth.json). Only players with a known birthplace can share a board with these links.
- **Word play:** "Last name is a job", "Last name is also a first name".

Fairness: every hand-made list has a `near` set kept off its boards (interim coaches, semi-signature shoes, anyone sharing a surname with another player for family links, players active in a season the list couldn't check). `FUNCATS_VERBOSE=1` prints list names that don't match a player.
Quads days from Dec 24 (day 33) on were rebuilt with these (`requads.py <sport> 32` for both eras and soccer, `requads_mix.py <old sets> 32 nba nfl nhl mlb`, `requads_spares.py <sport> 32`). New link types are weighted up and plain team groups down (`funcats.TYPE_W`).
`more_players.py soccer` now works too (sets/soccer.more.json).
