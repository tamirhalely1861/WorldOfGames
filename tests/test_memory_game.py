import unittest
from unittest import mock

import MemoryGame
from tests.helpers import console


class GenerateSequenceTests(unittest.TestCase):
    def test_length_and_range(self):
        for difficulty in range(1, 6):
            for _ in range(200):
                sequence = MemoryGame.generate_sequence(difficulty)
                self.assertEqual(len(sequence), difficulty)
                self.assertTrue(all(1 <= n <= 101 for n in sequence))

    def test_both_ends_of_range_are_possible(self):
        seen = set()
        for _ in range(3000):
            seen.update(MemoryGame.generate_sequence(5))
        self.assertIn(1, seen)
        self.assertIn(101, seen)


class ShowSequenceTests(unittest.TestCase):
    def test_shows_waits_then_clears_screen(self):
        calls = []
        with mock.patch("MemoryGame.time.sleep",
                        side_effect=lambda s: calls.append(("sleep", s))), \
                mock.patch("MemoryGame.Screen_cleaner",
                           side_effect=lambda: calls.append(("clear",))), \
                console() as out:
            MemoryGame.show_sequence([7, 101, 1])
        self.assertIn("7 101 1", out.getvalue())
        self.assertEqual(calls, [("sleep", 0.7), ("clear",)])


class GetListFromUserTests(unittest.TestCase):
    def ask(self, difficulty, *answers):
        with console(*answers) as out:
            numbers = MemoryGame.get_list_from_user(difficulty)
        return numbers, out.getvalue()

    def test_valid_input(self):
        self.assertEqual(self.ask(3, "5 1 101")[0], [5, 1, 101])

    def test_extra_spaces_and_tabs(self):
        self.assertEqual(self.ask(2, "  5 \t 9  ")[0], [5, 9])

    def test_wrong_count_reprompts(self):
        numbers, output = self.ask(3, "", "1 2", "1 2 3 4", "1 2 3")
        self.assertEqual(numbers, [1, 2, 3])
        self.assertEqual(output.count("exactly 3 numbers"), 3)

    def test_non_numbers_reprompt(self):
        numbers, output = self.ask(2, "a b", "1.5 2", "1,2", "1 2")
        self.assertEqual(numbers, [1, 2])

    def test_out_of_range_reprompts(self):
        numbers, output = self.ask(2, "0 5", "5 102", "1 101")
        self.assertEqual(numbers, [1, 101])
        self.assertEqual(output.count("between 1 and 101"), 2)

    def test_negative_numbers_reprompt(self):
        numbers, output = self.ask(2, "-3 4", "3 4")
        self.assertEqual(numbers, [3, 4])
        self.assertIn("whole numbers only", output)

    def test_only_plain_digits_are_accepted(self):
        # int() would turn these into numbers, but they aren't what the
        # player saw on screen.
        weird = ["+5", "1_0", "٥", "５"]
        for token in weird:
            with self.subTest(token=token):
                numbers, output = self.ask(1, token, "5")
                self.assertEqual(numbers, [5])
                self.assertEqual(output.count("Enter the 1 numbers"), 2)


class IsListEqualTests(unittest.TestCase):
    def test_order_matters(self):
        self.assertTrue(MemoryGame.is_list_equal([1, 2], [1, 2]))
        self.assertFalse(MemoryGame.is_list_equal([1, 2], [2, 1]))
        self.assertFalse(MemoryGame.is_list_equal([1, 2], [1, 3]))


class MemoryPlayTests(unittest.TestCase):
    def play(self, sequence, answer):
        with mock.patch("MemoryGame.generate_sequence", return_value=sequence), \
                mock.patch("MemoryGame.time.sleep"), \
                mock.patch("MemoryGame.Screen_cleaner") as clear, \
                console(answer) as out:
            result = MemoryGame.play(len(sequence))
        clear.assert_called_once()
        return result, out.getvalue()

    def test_win_every_difficulty(self):
        for difficulty in range(1, 6):
            sequence = list(range(10, 10 + difficulty))
            answer = " ".join(map(str, sequence))
            self.assertIs(self.play(sequence, answer)[0], True)

    def test_loss_shows_sequence(self):
        result, output = self.play([4, 8, 15], "4 15 8")
        self.assertIs(result, False)
        self.assertIn("The sequence was: 4 8 15", output)

    def test_duplicates_in_sequence(self):
        self.assertIs(self.play([7, 7, 7], "7 7 7")[0], True)


if __name__ == "__main__":
    unittest.main()
