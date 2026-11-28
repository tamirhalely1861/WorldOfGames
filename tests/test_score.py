import os
import unittest
from unittest import mock

import Score
from Utils import BAD_RETURN_CODE
from tests.helpers import TempScoreFileTestCase, console


class PointsTests(unittest.TestCase):
    def test_points_table(self):
        self.assertEqual([Score.points_for_win(d) for d in range(1, 6)],
                         [8, 11, 14, 17, 20])

    def test_invalid_difficulty(self):
        for bad in (0, 6, -1, 2.5, "3", None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    Score.points_for_win(bad)


class ReadScoreTests(TempScoreFileTestCase):
    def test_missing_file(self):
        self.assertEqual(Score.read_score(), 0)
        with self.assertRaises(Score.ScoreFileMissingError):
            Score.read_score(missing_ok=False)
        self.assertFalse(os.path.exists(self.score_path))

    def test_valid_contents(self):
        for content, expected in [("0", 0), ("34", 34), ("34\n", 34),
                                  ("  34  \r\n", 34), ("007", 7),
                                  ("123456789012345678901234567890",
                                   123456789012345678901234567890)]:
            with self.subTest(content=content):
                self.write_raw(content)
                self.assertEqual(Score.read_score(), expected)

    def test_utf8_bom_is_accepted(self):
        # Some Windows editors add a byte-order mark when saving.
        self.write_raw("﻿42\n")
        self.assertEqual(Score.read_score(), 42)

    def test_invalid_contents(self):
        for content in ["", "   \n", "abc", "-5", "+5", "1.5", "12 34",
                        "1_000", "0x10", "٣", "34\n35", "NaN"]:
            with self.subTest(content=content):
                self.write_raw(content)
                with self.assertRaises(Score.ScoreFileInvalidError):
                    Score.read_score()
                with self.assertRaises(Score.ScoreFileInvalidError):
                    Score.read_score(missing_ok=False)

    def test_non_utf8_bytes(self):
        with open(self.score_path, "wb") as f:
            f.write(b"\xff\xfe\x00\x01")
        with self.assertRaises(Score.ScoreError):
            Score.read_score()

    def test_path_is_a_directory(self):
        os.mkdir(self.score_path)
        with self.assertRaises(Score.ScoreFileUnreadableError):
            Score.read_score()

    def test_permission_error(self):
        self.write_raw("10")
        with mock.patch("builtins.open", side_effect=PermissionError("no")):
            with self.assertRaises(Score.ScoreFileUnreadableError):
                Score.read_score()


class WriteScoreTests(TempScoreFileTestCase):
    def test_writes_number_and_newline(self):
        Score.write_score(12)
        self.assertEqual(self.read_raw().strip(), "12")
        self.assertEqual(self.temp_dir_entries(), ["Scores.txt"])

    def test_rejects_invalid_values(self):
        for bad in (-1, 1.5, "3", None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(Score.ScoreFileWriteError):
                    Score.write_score(bad)
        self.assertFalse(os.path.exists(self.score_path))

    def test_missing_directory_is_a_failure(self):
        missing = os.path.join(self.temp_dir, "nope", "Scores.txt")
        with mock.patch.object(Score, "SCORES_FILE_PATH", missing):
            with self.assertRaises(Score.ScoreFileWriteError):
                Score.write_score(5)

    def test_failed_replace_keeps_old_file_and_cleans_up(self):
        self.write_raw("50\n")
        with mock.patch("Score.os.replace", side_effect=PermissionError("no")):
            with self.assertRaises(Score.ScoreFileWriteError):
                Score.write_score(60)
        self.assertEqual(self.read_raw(), "50\n")
        self.assertEqual(self.temp_dir_entries(), ["Scores.txt"])

    def test_failed_temp_write_keeps_old_file(self):
        self.write_raw("50\n")
        with mock.patch("Score.os.fdopen", side_effect=OSError("disk full")):
            with self.assertRaises(Score.ScoreFileWriteError):
                Score.write_score(60)
        self.assertEqual(self.read_raw(), "50\n")
        self.assertEqual(self.temp_dir_entries(), ["Scores.txt"])


class AddScoreTests(TempScoreFileTestCase):
    def add(self, difficulty):
        with console() as out:
            result = Score.add_score(difficulty)
        return result, out.getvalue()

    def test_first_win_creates_file(self):
        self.assertEqual(self.add(3)[0], 14)
        self.assertEqual(self.read_raw().strip(), "14")

    def test_wins_accumulate_for_all_difficulties(self):
        total = 0
        for difficulty, points in zip(range(1, 6), [8, 11, 14, 17, 20]):
            total += points
            self.assertEqual(self.add(difficulty)[0], total)
        self.assertEqual(self.read_raw().strip(), "70")

    def test_spec_example(self):
        self.write_raw("20")
        self.assertEqual(self.add(3)[0], 34)

    def test_existing_zero(self):
        self.write_raw("0")
        self.assertEqual(self.add(1)[0], 8)

    def test_corrupt_file_untouched(self):
        for content in ["", "abc", "-5", "1.5"]:
            with self.subTest(content=content):
                self.write_raw(content)
                result, output = self.add(2)
                self.assertEqual(result, BAD_RETURN_CODE)
                self.assertIn("NOT updated", output)
                self.assertEqual(self.read_raw(), content)

    def test_invalid_difficulty_untouched(self):
        self.write_raw("10")
        self.assertEqual(self.add(9)[0], BAD_RETURN_CODE)
        self.assertEqual(self.read_raw(), "10")

    def test_write_failure_reports_bad_code(self):
        self.write_raw("10")
        with mock.patch("Score.os.replace", side_effect=PermissionError("no")):
            result, output = self.add(1)
        self.assertEqual(result, BAD_RETURN_CODE)
        self.assertIn("NOT updated", output)
        self.assertEqual(self.read_raw(), "10")

    def test_error_message_prints_on_any_console(self):
        # The message must not crash a console that can't show the bad text.
        self.write_raw("٣中")
        result, output = self.add(1)
        self.assertEqual(result, BAD_RETURN_CODE)
        output.encode("ascii")  # raises if non-ASCII leaked into the message


if __name__ == "__main__":
    unittest.main()
