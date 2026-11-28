# World of Games (WoG)

A small Python console application that bundles three playable games behind a
single menu. This is **Part 2** of a cumulative DevOps project: Part 1 built
the games, Part 2 adds a persistent score and a small web service that shows
it. Later parts add containers, automation and deployment.

## The games

| # | Game | How it works |
|---|------|--------------|
| 1 | **Memory Game** | A sequence of random numbers (1–101) is shown for 0.7 seconds, the screen clears, and you type it back in the same order. |
| 2 | **Guess Game** | The computer picks a secret number from 1 to the difficulty, and you get one valid guess to match it. |
| 3 | **Currency Roulette** | A random amount of 1–100 USD is converted to ILS using a live exchange rate, and you estimate its value. Higher difficulty narrows the accepted range. |

Every game offers difficulty levels **1–5**: higher difficulty means a larger
range (Guess), a longer sequence (Memory), or a tighter margin of error
(Currency Roulette).

## Scoring

Each win adds points to a single shared score total saved in `Scores.txt`:

```
POINTS_OF_WINNING = (difficulty * 3) + 5
```

| Difficulty | 1 | 2 | 3 | 4 | 5 |
|------------|---|---|---|---|---|
| Points     | 8 | 11 | 14 | 17 | 20 |

A loss, invalid input or a cancelled round adds nothing.

- If `Scores.txt` doesn't exist, the score starts at 0 and the file is created
  on the first win.
- `Scores.txt` must contain one non-negative whole number. If it is empty,
  contains other text or holds a negative number, the game reports an error
  and leaves the file alone; it never resets your score silently.
- Permission or write errors are reported and the score is not updated.
  Writes go to a temporary file first, so a failed save can't damage the
  existing score.

All score storage lives in `Score.py`, so it can be replaced by a database later.

### Where the score file lives

The console game and the score web service always use the same file, set in
one place (`Utils.SCORES_FILE_PATH`):

- By default it's `Scores.txt` next to the program files, whichever folder you
  start the programs from.
- Set the `WOG_SCORES_FILE` environment variable to use another file. The
  container sets `WOG_SCORES_FILE=/Scores.txt`.

## Score web service

`MainScores.py` is a Flask app that shows the saved score in a browser. Games
are still played in the console; the page reads the score fresh on every
request, so refreshing it after a win shows the new total without restarting
the service.

```bash
python MainScores.py
```

Then open <http://127.0.0.1:5000>. The page title is **Scores Game** and the
value is inside the element with `id="score"`:

```html
<h1>The score is <span id="score">34</span></h1>
```

If no score has been saved yet, or `Scores.txt` is empty, invalid or can't be
read, the page shows a red error message in the same `id="score"` element and
returns HTTP status **500**. It never shows a made-up score, and the page
doesn't reveal file paths (the full error goes to the service's log).

| Variable | Default | Meaning |
|----------|---------|---------|
| `WOG_SCORES_FILE` | `Scores.txt` next to the code | Score file to read |
| `WOG_HOST` | `127.0.0.1` | Address to listen on (`0.0.0.0` in the container) |
| `WOG_PORT` | `5000` | Port to listen on |

## Project structure

```
WorldOfGames/
├── MainGame.py              # Entry point: name -> welcome -> menu -> result
├── MainScores.py            # Flask web service that shows the saved score
├── templates/
│   └── score.html           # Score page (shows the score or a red error)
├── Live.py                  # Welcome message, game menu, difficulty selection
├── GuessGame.py             # Guess Game logic
├── MemoryGame.py            # Memory Game logic
├── CurrencyRouletteGame.py  # Currency Roulette logic + live USD->ILS rate
├── Score.py                 # Score persistence (read/validate/save Scores.txt)
├── Utils.py                 # Shared constants, input helper, screen cleaner
├── tests/                   # Automated tests (unittest)
├── requirements.txt         # External dependencies
└── README.md
```

Menu logic lives in `Live.py`; each game keeps its own rules in its own module.

## Requirements

- **Python 3.9+**
- [`requests`](https://pypi.org/project/requests/), used by Currency Roulette
  to fetch the exchange rate.
- [`Flask`](https://pypi.org/project/Flask/), used by the score web service.

## Setup

```bash
# (optional) create and activate a virtual environment
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt
```

## Run

```bash
python MainGame.py      # play games in the console
python MainScores.py    # (separate terminal) show the score at http://127.0.0.1:5000
```

On Windows, if `python` only prints "Python", use `py` instead (for example
`py MainGame.py`).

You will be asked for your name, see the welcome message, choose a game (1–3)
and a difficulty (1–5), then play one round and get a win or loss result.
A win shows your updated total score.

## Tests

The automated tests cover every module and all three games, including edge
cases such as invalid input, every difficulty level, corrupt or missing score
files, failed writes and the web service's error page. They never touch your
real `Scores.txt`, and they don't need the internet (the exchange-rate API is
simulated).

```bash
python -m unittest discover -s tests -t . -v
```

## Notes

- **Currency Roulette** reads the USD→ILS rate from the free, key-less
  [Frankfurter API](https://frankfurter.dev/). If the rate can't be fetched
  (no internet, timeout, bad response), the round is cancelled and never counts
  as a win. The other two games work fully offline.
- **Memory Game** clears the terminal after showing the sequence, so it's best
  run in a real terminal window rather than a limited output pane.
- Input is validated throughout: empty text, non-numbers, decimals and
  out-of-range values are rejected with a clear message and re-prompted, so bad
  input never crashes the app or starts an unintended game.
