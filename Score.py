"""Score persistence for World of Games.

The application keeps a single shared score total. All reading and writing of
that total lives in this module, so the text-file storage used here can later
be replaced (for example by a database) without touching the game flow.

Storage rules:
  * The score file holds exactly one non-negative whole number.
  * If the file does not exist yet, the score starts from 0 and the file is
    created when the first win is saved.
  * An existing file that is empty, contains invalid text or a negative number
    is reported as an error and is never overwritten.
  * Permission and other I/O errors are failures, never a reason to reset.
"""

import os
import tempfile

from Utils import BAD_RETURN_CODE, SCORES_FILE_NAME

MIN_DIFFICULTY = 1
MAX_DIFFICULTY = 5
POINTS_PER_LEVEL = 3
BASE_POINTS = 5

# Kept next to the program files so the score survives restarts no matter
# which directory the application is started from.
SCORES_FILE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), SCORES_FILE_NAME
)


class ScoreError(Exception):
    """Raised when the saved score cannot be read or written safely."""


def points_for_win(difficulty):
    """Return the points awarded for winning a round at `difficulty`.

    POINTS_OF_WINNING = (difficulty * 3) + 5, so difficulties 1-5 award
    8, 11, 14, 17 and 20 points.
    """
    if (
        isinstance(difficulty, bool)
        or not isinstance(difficulty, int)
        or not MIN_DIFFICULTY <= difficulty <= MAX_DIFFICULTY
    ):
        raise ValueError(
            f"difficulty must be a whole number from {MIN_DIFFICULTY} "
            f"to {MAX_DIFFICULTY}, got {difficulty!r}"
        )
    return (difficulty * POINTS_PER_LEVEL) + BASE_POINTS


def read_score():
    """Return the saved score, or 0 if no score file exists yet.

    Raises ScoreError if the file exists but cannot be read, or does not
    contain a single non-negative whole number.
    """
    try:
        with open(SCORES_FILE_PATH, "r", encoding="utf-8") as scores_file:
            content = scores_file.read().strip()
    except FileNotFoundError:
        return 0
    except (OSError, UnicodeDecodeError) as error:
        raise ScoreError(
            f"could not read score file '{SCORES_FILE_PATH}': {error}"
        ) from error

    if not content:
        raise ScoreError(f"score file '{SCORES_FILE_PATH}' is empty")
    # Only plain ASCII digits are accepted: this rejects negative numbers,
    # decimals, extra words and multiple values.
    if not (content.isascii() and content.isdigit()):
        # Shown with ascii() and shortened so any console can print it.
        preview = content if len(content) <= 40 else content[:40] + "..."
        raise ScoreError(
            f"score file '{SCORES_FILE_PATH}' must contain one non-negative "
            f"whole number, but contains {preview!a}"
        )
    return int(content)


def write_score(score):
    """Save `score` as the new total.

    The value is written to a temporary file first and then moved over the
    score file, so a failed write never leaves a truncated or partial score.
    Raises ScoreError if the score cannot be saved.
    """
    if isinstance(score, bool) or not isinstance(score, int) or score < 0:
        raise ScoreError(f"refusing to save invalid score {score!r}")

    directory = os.path.dirname(SCORES_FILE_PATH)
    temp_path = None
    try:
        fd, temp_path = tempfile.mkstemp(
            dir=directory, prefix=".scores-", suffix=".tmp"
        )
        with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
            temp_file.write(f"{score}\n")
        os.replace(temp_path, SCORES_FILE_PATH)
        temp_path = None
    except OSError as error:
        raise ScoreError(
            f"could not write score file '{SCORES_FILE_PATH}': {error}"
        ) from error
    finally:
        if temp_path is not None:
            try:
                os.remove(temp_path)
            except OSError:
                pass


def add_score(difficulty):
    """Add the points for a win at `difficulty` to the saved score.

    Returns the new total on success. On any failure the saved score is left
    unchanged, a clear error is printed and BAD_RETURN_CODE is returned.
    """
    try:
        points = points_for_win(difficulty)
        current_score = read_score()
        new_score = current_score + points
        write_score(new_score)
    except (ScoreError, ValueError) as error:
        print(f"Error: your score was NOT updated ({error}).")
        return BAD_RETURN_CODE
    return new_score
