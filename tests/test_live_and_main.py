"""Menu flow (Live.py) and full console runs (MainGame.py) for all games."""

import unittest
from decimal import Decimal
from unittest import mock

import CurrencyRouletteGame
import Live
import MainGame
from tests.helpers import TempScoreFileTestCase, console


class WelcomeAndMenuTests(unittest.TestCase):
    def test_welcome(self):
        message = Live.welcome("Dana")
        self.assertIn("Hello Dana and welcome to the World of Games (WoG).",
                      message)
        self.assertIn("Here you can find many cool games to play.", message)

    def test_choose_each_game(self):
        for number, (title, module, _description) in Live.GAMES.items():
            with console(str(number)):
                self.assertEqual(Live.choose_game(), (title, module))

    def test_menu_lists_all_games_and_reprompts(self):
        with console("0", "4", "x", "2") as out:
            title, _module = Live.choose_game()
        output = out.getvalue()
        self.assertEqual(title, "Guess Game")
        for number, (name, _m, _d) in Live.GAMES.items():
            self.assertIn(f"{number}. {name}", output)
        self.assertEqual(output.count("Enter your choice"), 4)

    def test_choose_difficulty(self):
        with console("0", "6", "", "3"):
            self.assertEqual(Live.choose_difficulty(), 3)


class FakeGame:
    def __init__(self, outcome):
        self.outcome = outcome
        self.calls = []

    def play(self, difficulty):
        self.calls.append(difficulty)
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome


class LoadGameTests(TempScoreFileTestCase):
    def run_with(self, outcome, difficulty=4):
        game = FakeGame(outcome)
        with mock.patch.object(Live, "choose_game", return_value=("Fake", game)), \
                mock.patch.object(Live, "choose_difficulty",
                                  return_value=difficulty), \
                mock.patch.object(Live.Score, "add_score",
                                  wraps=Live.Score.add_score) as add, \
                console() as out:
            result = Live.load_game()
        self.assertEqual(game.calls, [difficulty])
        return result, add, out.getvalue()

    def test_win_adds_score_once(self):
        result, add, output = self.run_with(True)
        self.assertIs(result, True)
        add.assert_called_once_with(4)
        self.assertIn("total score is now 17", output)

    def test_loss_adds_nothing(self):
        self.write_raw("10")
        result, add, _ = self.run_with(False)
        self.assertIs(result, False)
        add.assert_not_called()
        self.assertEqual(self.read_raw(), "10")

    def test_truthy_non_bool_is_not_a_win(self):
        for outcome in (1, "yes", [1], None):
            with self.subTest(outcome=outcome):
                result, add, _ = self.run_with(outcome)
                self.assertIs(result, False)
                add.assert_not_called()

    def test_technical_errors_cancel_round(self):
        for error in (RuntimeError("boom"), EOFError(),
                      CurrencyRouletteGame.RateUnavailableError("down")):
            with self.subTest(error=type(error).__name__):
                result, add, output = self.run_with(error)
                self.assertIsNone(result)
                add.assert_not_called()
                self.assertIn("Round cancelled", output)
        self.assertEqual(self.temp_dir_entries(), [])

    def test_win_with_corrupt_file_does_not_claim_success(self):
        self.write_raw("oops")
        result, add, output = self.run_with(True)
        self.assertIs(result, True)
        add.assert_called_once()
        self.assertIn("NOT updated", output)
        self.assertNotIn("Score saved", output)
        self.assertEqual(self.read_raw(), "oops")


class MainGameEndToEndTests(TempScoreFileTestCase):
    """Run MainGame.main() for every game with scripted console input."""

    def main(self, *answers):
        with console(*answers) as out:
            MainGame.main()
        return out.getvalue()

    def score(self):
        return self.read_raw().strip()

    # Memory Game (menu option 1)
    def memory(self, sequence, typed, difficulty):
        with mock.patch("MemoryGame.generate_sequence", return_value=sequence), \
                mock.patch("MemoryGame.time.sleep"), \
                mock.patch("MemoryGame.Screen_cleaner"):
            return self.main("Ana", "1", str(difficulty), typed)

    def test_memory_win_and_loss(self):
        output = self.memory([12, 99, 5], "12 99 5", 3)
        self.assertIn("Well done", output)
        self.assertEqual(self.score(), "14")
        output = self.memory([12, 99, 5], "12 5 99", 3)
        self.assertIn("Better luck", output)
        self.assertEqual(self.score(), "14")

    # Guess Game (menu option 2)
    def guess(self, secret, typed, difficulty):
        with mock.patch("GuessGame.random.randint", return_value=secret):
            return self.main("Ben", "2", str(difficulty), typed)

    def test_guess_win_and_loss(self):
        self.assertIn("Well done", self.guess(5, "5", 5))
        self.assertEqual(self.score(), "20")
        self.assertIn("Better luck", self.guess(5, "4", 5))
        self.assertEqual(self.score(), "20")

    # Currency Roulette (menu option 3)
    def currency(self, typed, difficulty, rate=3.71):
        with mock.patch("CurrencyRouletteGame.random.randint", return_value=10), \
                mock.patch("CurrencyRouletteGame.get_usd_to_ils_rate",
                           return_value=rate):
            return self.main("Cy", "3", str(difficulty), typed)

    def test_currency_win_and_loss(self):
        self.assertIn("Well done", self.currency("38", 2))
        self.assertEqual(self.score(), "11")
        self.assertIn("Better luck", self.currency("41", 2))
        self.assertEqual(self.score(), "11")

    def test_currency_api_down_cancels_without_points(self):
        with mock.patch("CurrencyRouletteGame.requests.get",
                        side_effect=CurrencyRouletteGame.requests.ConnectionError("offline")):
            output = self.main("Cy", "3", "1")
        self.assertIn("Round cancelled", output)
        self.assertNotIn("Well done", output)
        self.assertNotIn("Better luck", output)
        self.assertEqual(self.temp_dir_entries(), [])

    def test_all_games_share_one_total(self):
        self.memory([1], "1", 1)                     # +8
        self.guess(2, "2", 2)                        # +11
        self.currency(str(Decimal("37.10")), 5)      # +20
        self.assertEqual(self.score(), "39")

    def test_empty_name_defaults_to_player(self):
        with mock.patch("GuessGame.random.randint", return_value=1):
            output = self.main("   ", "2", "1", "1")
        self.assertIn("Hello Player and welcome", output)

    def test_invalid_menu_input_is_reprompted(self):
        with mock.patch("GuessGame.random.randint", return_value=1):
            output = self.main("Dee", "9", "two", "2", "0", "1", "1")
        self.assertIn("Well done", output)
        self.assertEqual(self.score(), "8")

    def test_closing_console_at_menu_exits_cleanly(self):
        # Ctrl+Z/Ctrl+D (end of input) or Ctrl+C at a prompt should end the
        # game with a short message, not a Python traceback.
        for interrupt in (EOFError(), KeyboardInterrupt()):
            with self.subTest(interrupt=type(interrupt).__name__):
                with mock.patch.object(MainGame, "load_game",
                                       side_effect=interrupt), \
                        console("Eve") as out:
                    MainGame.main()
                self.assertIn("Goodbye", out.getvalue())


if __name__ == "__main__":
    unittest.main()
