"""Entry point for the World of Games application."""

from Live import welcome, load_game


def main():
    try:
        name = input("Please enter your name: ").strip() or "Player"
        print(welcome(name))
        result = load_game()
    except (EOFError, KeyboardInterrupt):
        # The player closed the input (Ctrl+Z / Ctrl+D) or pressed Ctrl+C.
        print("\nGoodbye!")
        return

    if result is True:
        print("\nWell done! You won this round.")
    elif result is False:
        print("\nBetter luck next time!")
    # result is None: the round was cancelled; load_game already explained why.


if __name__ == "__main__":
    main()
