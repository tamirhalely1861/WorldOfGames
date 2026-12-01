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

import Utils
from Utils import BAD_RETURN_CODE

MIN_DIFFICULTY = 1
MAX_DIFFICULTY = 5
POINTS_PER_LEVEL = 3
BASE_POINTS = 5

# Where the score is stored. The location is configured once in Utils so the
# console game and the score web service always use the same file.
SCORES_FILE_PATH = Utils.SCORES_FILE_PATH


class ScoreError(Exception):
    """Raised when the saved score cannot be read or written safely."""


class ScoreFileMissingError(ScoreError):
    """No score has been saved yet (the score file does not exist)."""


class ScoreFileInvalidError(ScoreError):
    """The score file is empty or does not hold one non-negative number."""


class ScoreFileUnreadableError(ScoreError):
    """The score file exists but could not be read (permissions, I/O)."""


class ScoreFileWriteError(ScoreError):
    """The new score could not be saved."""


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


def read_score(missing_ok=True):
    """Return the saved score.

    If no score file exists yet, return 0 when `missing_ok` is True (the
    console game starts from zero) or raise ScoreFileMissingError when it is
    False (the web service must not show a made-up score).

    Raises ScoreFileUnreadableError if the file cannot be read, and
    ScoreFileInvalidError if it does not hold one non-negative whole number.
    """
    try:
        # utf-8-sig also accepts a byte-order mark that some Windows editors
        # add when the file is saved by hand.
        with open(SCORES_FILE_PATH, "r", encoding="utf-8-sig") as scores_file:
            content = scores_file.read().strip()
    except FileNotFoundError as error:
        if missing_ok:
            return 0
        raise ScoreFileMissingError(
            f"score file '{SCORES_FILE_PATH}' does not exist"
        ) from error
    except (OSError, UnicodeDecodeError) as error:
        raise ScoreFileUnreadableError(
            f"could not read score file '{SCORES_FILE_PATH}': {error}"
        ) from error

    if not content:
        raise ScoreFileInvalidError(f"score file '{SCORES_FILE_PATH}' is empty")
    # Only plain ASCII digits are accepted: this rejects negative numbers,
    # decimals, extra words and multiple values.
    if not (content.isascii() and content.isdigit()):
        # Shown with ascii() and shortened so any console can print it.
        preview = content if len(content) <= 40 else content[:40] + "..."
        raise ScoreFileInvalidError(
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
        raise ScoreFileWriteError(f"refusing to save invalid score {score!r}")

    directory = os.path.dirname(SCORES_FILE_PATH)
    temp_path = None
    try:
        fd, temp_path = tempfile.mkstemp(
            dir=directory, prefix=".scores-", suffix=".tmp"
        )
        try:
            temp_file = os.fdopen(fd, "w", encoding="utf-8")
        except BaseException:
            # Close the raw handle, otherwise Windows can't delete the file.
            os.close(fd)
            raise
        with temp_file:
            temp_file.write(f"{score}\n")
        os.replace(temp_path, SCORES_FILE_PATH)
        temp_path = None
    except OSError as error:
        raise ScoreFileWriteError(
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
