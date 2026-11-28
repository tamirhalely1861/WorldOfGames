import unittest
from unittest import mock

import GuessGame
from tests.helpers import console


class GenerateNumberTests(unittest.TestCase):
    def test_stays_in_range_for_every_difficulty(self):
        for difficulty in range(1, 6):
            seen = {GuessGame.generate_number(difficulty) for _ in range(500)}
            self.assertTrue(seen <= set(range(1, difficulty + 1)), seen)
            # With 500 draws every value should come up.
            self.assertEqual(seen, set(range(1, difficulty + 1)))

    def test_difficulty_one_is_always_one(self):
        self.assertEqual(GuessGame.generate_number(1), 1)


class CompareResultsTests(unittest.TestCase):
    def test_compare(self):
        self.assertTrue(GuessGame.compare_results(3, 3))
        self.assertFalse(GuessGame.compare_results(3, 4))


class GuessInputTests(unittest.TestCase):
    def test_rejects_out_of_range_and_invalid(self):
        with console("0", "6", "x", "2.0", "", "-1", "5") as out:
            guess = GuessGame.get_guess_from_user(5)
        self.assertEqual(guess, 5)
        self.assertEqual(out.getvalue().count("Guess a number"), 7)

    def test_range_follows_difficulty(self):
        with console("3", "2") as out:
            guess = GuessGame.get_guess_from_user(2)
        self.assertEqual(guess, 2)
        self.assertIn("between 1 and 2", out.getvalue())


class GuessPlayTests(unittest.TestCase):
    def play(self, secret, *answers, difficulty=5):
        with mock.patch("GuessGame.random.randint", return_value=secret), \
                console(*answers) as out:
            result = GuessGame.play(difficulty)
        return result, out.getvalue()

    def test_win(self):
        result, output = self.play(4, "4")
        self.assertIs(result, True)
        self.assertIn("Correct", output)

    def test_loss_reveals_number(self):
        result, output = self.play(4, "2")
        self.assertIs(result, False)
        self.assertIn("The number was 4", output)

    def test_secret_not_shown_before_guess(self):
        _result, output = self.play(4, "4")
        before_guess = output.split("Guess a number")[0]
        self.assertNotIn("4", before_guess)

    def test_every_difficulty_win_and_loss(self):
        for difficulty in range(1, 6):
            self.assertIs(self.play(difficulty, str(difficulty),
                                    difficulty=difficulty)[0], True)
            if difficulty > 1:
                self.assertIs(self.play(difficulty, "1",
                                        difficulty=difficulty)[0], False)


if __name__ == "__main__":
    unittest.main()
