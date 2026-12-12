<p align="center">
  <img src="logo.svg" alt="Shootaround logo" width="96" height="96">
</p>

<h1 align="center">Shootaround</h1>

<p align="center">
  <strong>Six quick daily sports puzzles. New ones every day at midnight.</strong><br>
  NBA · NFL · NHL · MLB · Soccer, free in your browser, no sign-up.
</p>

<p align="center">
  <a href="https://derek1267.github.io/Shootaround/"><strong>▶ Try it: derek1267.github.io/Shootaround</strong></a>
</p>

---

<p align="center"><img src="docs/shootaround.png" alt="Shootaround: six daily games for NBA, NFL, NHL, MLB and soccer" width="760"></p>

## The games

- 🧭 **Journey:** see every team a player suited up for, in order, and name him in 6 guesses.
- 🟪 **Quads:** sort 16 players into 4 hidden groups of 4.
- 📊 **Digits:** name the player from his career numbers.
- ↕️ **Flip:** five quick calls on who has the bigger number.
- 🎯 **Pinpoint:** find the player at a spot on a career list ("Who is #50 in career points?") or the one closest to a number ("Who's closest to 20,000 points?"). Each guess shows how far off you are, with six guesses.
- 📶 **Stack:** put five players in order on a career list, most at the top. Three tries; players in the right spot lock in green.

Each sport has its own set of all six games, its own streaks, an archive of past days and a spoiler-free result to share.

**Modern or All-time:** pick Modern for players from the 2010s and 2020s, or All-time to go back to 1980. Each era has its own daily puzzles and streaks. (Soccer has one set, since its data starts in 2012–13.)

## How it's built

The site is one static `index.html` (plain HTML, CSS and JavaScript) that reads a year of puzzles from JSON files, served with GitHub Pages. The puzzles are generated from real stats with Python scripts in [`build/`](build/), which also check every answer. See [build/README.md](build/README.md) to run or rebuild your own copy. Stats and streaks are saved only in your browser.

## Data

NBA from Basketball-Reference via [bball-reference-datasets](https://github.com/sumitrodatta/bball-reference-datasets), NFL from [nflverse](https://github.com/nflverse/nflverse-data) (CC-BY-4.0), NHL from NHL.com via [natashk/NHL](https://github.com/natashk/NHL), MLB from the [Lahman Baseball Database](https://sabr.org/lahman-database/) via the [Lahman R package](https://github.com/cdalzell/Lahman), and soccer from Transfermarkt via [transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) (CC0; league numbers start in 2012–13).

Shootaround is a fan project and is not affiliated with the NBA, NFL, NHL, MLB, any soccer league, any team or any player.

## License

The code is under the [MIT License](LICENSE). The stats in the data files stay under their sources' terms.
