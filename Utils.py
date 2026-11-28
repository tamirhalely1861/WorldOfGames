import os

# Name of the file that stores the player's accumulated score.
SCORES_FILE_NAME = "Scores.txt"

# Returned by functions to signal that an operation failed.
# A valid score is always a non-negative whole number (0, 1, 2, ...), so -1
# can never be mistaken for a real score value.
BAD_RETURN_CODE = -1


def Screen_cleaner():
    """Clear the console screen (cls on Windows, clear elsewhere)."""
    os.system("cls" if os.name == "nt" else "clear")


def get_int_in_range(prompt, low, high):
    """Prompt the user until they enter a plain base-10 integer within [low, high].

    Only strings made up of digits are accepted, so inputs like "1_0", "1.5" or
    "" are rejected rather than silently converted.
    """
    while True:
        raw = input(prompt).strip()
        if not raw.isdigit():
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
