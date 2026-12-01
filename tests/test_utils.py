import os
import subprocess
import sys
import unittest
from unittest import mock

import Utils
from tests.helpers import console

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class GetIntInRangeTests(unittest.TestCase):
    def ask(self, *answers, low=1, high=5):
        with console(*answers) as out:
            value = Utils.get_int_in_range("> ", low, high)
        return value, out.getvalue()

    def test_accepts_bounds(self):
        self.assertEqual(self.ask("1")[0], 1)
        self.assertEqual(self.ask("5")[0], 5)

    def test_strips_surrounding_whitespace(self):
        self.assertEqual(self.ask("  3 \t")[0], 3)

    def test_reprompts_until_valid(self):
        bad = ["", "   ", "abc", "1.5", "-1", "+2", "1_0", "0x3", "3 4",
               "²", "0", "6", "999999999999999999999"]
        value, output = self.ask(*bad, "4")
        self.assertEqual(value, 4)
        self.assertEqual(output.count("> "), len(bad) + 1)

    def test_rejects_non_ascii_digits(self):
        # Arabic-Indic and full-width digits are "digits" to Python but are
        # not what the player is asked to type.
        value, output = self.ask("٣", "３", "2")
        self.assertEqual(value, 2)
        self.assertEqual(output.count("> "), 3)

    def test_leading_zeros_are_allowed(self):
        self.assertEqual(self.ask("03")[0], 3)

    def test_closed_input_raises_eof(self):
        with self.assertRaises(EOFError):
            self.ask()


class ScreenCleanerTests(unittest.TestCase):
    def test_uses_platform_command(self):
        with mock.patch("Utils.os.system") as system:
            Utils.Screen_cleaner()
        expected = "cls" if os.name == "nt" else "clear"
        system.assert_called_once_with(expected)


class ConstantsTests(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(Utils.SCORES_FILE_NAME, "Scores.txt")
        self.assertEqual(Utils.BAD_RETURN_CODE, -1)
        self.assertLess(Utils.BAD_RETURN_CODE, 0)

    def path_from(self, cwd, env_value=None):
        env = {k: v for k, v in os.environ.items() if k != "WOG_SCORES_FILE"}
        if env_value is not None:
            env["WOG_SCORES_FILE"] = env_value
        code = (f"import sys; sys.path.insert(0, {PROJECT_DIR!r}); "
                "import Utils, Score; "
                "assert Utils.SCORES_FILE_PATH == Score.SCORES_FILE_PATH; "
                "print(Utils.SCORES_FILE_PATH)")
        return subprocess.run([sys.executable, "-c", code], cwd=cwd, env=env,
                              capture_output=True, text=True,
                              check=True).stdout.strip()

    def test_default_path_is_next_to_code_from_any_folder(self):
        expected = os.path.join(PROJECT_DIR, "Scores.txt")
        self.assertEqual(self.path_from(PROJECT_DIR), expected)
        self.assertEqual(self.path_from(os.path.dirname(PROJECT_DIR)), expected)

    def test_env_var_overrides_and_is_made_absolute(self):
        parent = os.path.dirname(PROJECT_DIR)
        self.assertEqual(self.path_from(parent, "custom.txt"),
                         os.path.join(parent, "custom.txt"))

    def test_empty_env_var_falls_back_to_default(self):
        self.assertEqual(self.path_from(PROJECT_DIR, ""),
                         os.path.join(PROJECT_DIR, "Scores.txt"))


if __name__ == "__main__":
    unittest.main()
