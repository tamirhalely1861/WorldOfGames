"""Shared helpers for the World of Games application."""

import os

# Name of the file that stores the player's accumulated score.
SCORES_FILE_NAME = "Scores.txt"

# Environment variable that overrides where the score file lives. The
# container sets it to /Scores.txt.
SCORES_FILE_ENV_VAR = "WOG_SCORES_FILE"

# The one location of the score file, shared by the console game and the
# score web service. Without the override it sits next to the program files,
# so starting either program from another directory reads the same file.
SCORES_FILE_PATH = os.path.abspath(
    os.environ.get(SCORES_FILE_ENV_VAR)
    or os.path.join(os.path.dirname(os.path.abspath(__file__)), SCORES_FILE_NAME)
)

# Returned by functions to signal that an operation failed.
# A valid score is always a non-negative whole number (0, 1, 2, ...), so -1
# can never be mistaken for a real score value.
BAD_RETURN_CODE = -1


def Screen_cleaner():
    """Clear the console screen (cls on Windows, clear elsewhere)."""
    os.system("cls" if os.name == "nt" else "clear")


def is_plain_number(text):
    """Return True if `text` is made only of the ASCII digits 0-9."""
    return text.isascii() and text.isdigit()


def get_int_in_range(prompt, low, high):
    """Prompt the user until they enter a plain base-10 integer within [low, high].

    Only strings made up of the ASCII digits 0-9 are accepted, so inputs like
    "1_0", "1.5", "" or digits from other scripts are rejected rather than
    silently converted.
    """
    while True:
        raw = input(prompt).strip()
        if not is_plain_number(raw):
            print(f"Please enter a whole number between {low} and {high}.")
            continue
        try:
            value = int(raw)
        except ValueError:
            print(f"Please enter a whole number between {low} and {high}.")
            continue
        if low <= value <= high:
            return value
        print(f"Please enter a number between {low} and {high}.")
