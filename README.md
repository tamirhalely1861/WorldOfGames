# World of Games (WoG)

A small Python console application that bundles three playable games behind a
single menu. It also includes persistent score storage, a Flask score service,
a Docker Compose setup, and an optional browser end-to-end check.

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

`Utils.SCORES_FILE_PATH` selects the score file for both the console game and
the score service:

- When run on the host without an override, the console game uses the real
  project-root `Scores.txt` beside `Utils.py`.
- Set `WOG_SCORES_FILE` to use a different file. The container uses
  `WOG_SCORES_FILE=/Scores.txt`.
- For the isolated Compose/browser test, `tests/e2e-score.txt` (containing
  `100`) is mounted read-only at `/Scores.txt`. This test fixture is separate
  from the host's real `Scores.txt`; Compose fails if the fixture is missing
  instead of creating a directory in its place.

The browser check's accepted range of 1–1000 is only a test condition. The
application itself does not impose 1000 as a maximum score.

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

### Run the service in Docker

The Compose service listens on port `5000` inside the container and publishes
it as port `8777` on the host. Ensure the test fixture exists before startup:

```bash
docker compose up --build -d
```

Open <http://localhost:8777>. The port mapping is `host:container` (`8777:5000`);
`EXPOSE` documents the container port but does not publish it by itself. Stop
the service with:

```bash
docker compose down
```

For a direct `docker run` command that uses the same isolated score fixture,
see [docker-run-command.txt](./docker-run-command.txt).

## Component responsibilities

| Component | Responsibility |
|-----------|----------------|
| `MainGame.py`, `Live.py` | Start the console game, prompt for a name, show the menu, and run a selected round. |
| `MemoryGame.py`, `GuessGame.py`, `CurrencyRouletteGame.py` | Implement each game's rules. |
| `Score.py` | Read, validate, and safely update the shared score file. |
| `Utils.py` | Define the score-file path and provide shared input and terminal helpers. |
| `MainScores.py`, `templates/score.html` | Serve the current score as a web page. |
| `tests/` | Hold unit tests, the browser check, and its isolated score fixture. |
| `Dockerfile`, `docker-compose.yml` | Build and run the score service with the test fixture mounted read-only. |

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
├── tests/                   # Unit tests, e2e.py, and e2e-score.txt fixture
├── Dockerfile               # Container image for the score service
├── docker-compose.yml       # Service, port mapping, and isolated score mount
├── requirements.txt         # External dependencies
├── requirements-e2e.txt     # Optional Selenium/browser-test dependencies
└── README.md
```

Menu logic lives in `Live.py`; each game keeps its own rules in its own module.

## Requirements

- **Python 3.9+**
- [`requests`](https://pypi.org/project/requests/), used by Currency Roulette
  to fetch the exchange rate, and [`Flask`](https://pypi.org/project/Flask/),
  used by the score web service. Both are listed in `requirements.txt`.
- The optional browser test also needs Selenium and an installed Chrome
  browser. `requirements-e2e.txt` includes `requirements.txt` plus Selenium;
  Selenium is not required in the application container.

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

The browser check in `tests/e2e.py` requires Chrome and Selenium. Install the
optional dependencies, ensure `tests/e2e-score.txt` exists, and start the
Compose service. The fixture contains `100` and is mounted read-only at
`/Scores.txt` inside the container; it does not use or overwrite the console
game's `Scores.txt`.

```bash
pip install -r requirements-e2e.txt
docker compose up --build -d
python tests/e2e.py
docker compose down
```

It opens Chrome at <http://localhost:8777>. The process exits with `0` when the
score check passes and `-1` on failure (some systems display `-1` as `255`);
automation should treat any nonzero exit code as failure. The browser is closed
after the check, including if an exception occurs. It waits for the page's
`id="score"` element and accepts only a whole number from 1 through 1000.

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
