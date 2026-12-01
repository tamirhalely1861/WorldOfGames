"""Shared helpers for the World of Games tests."""

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from unittest import mock

import Score


class TempScoreFileTestCase(unittest.TestCase):
    """Point the score storage at a fresh temporary file for each test.

    The real Scores.txt is never read or written by the tests.
    """

    def setUp(self):
        super().setUp()
        self.temp_dir = tempfile.mkdtemp(prefix="wog-test-")
        self.addCleanup(shutil.rmtree, self.temp_dir, ignore_errors=True)
        self.score_path = os.path.join(self.temp_dir, "Scores.txt")
        patcher = mock.patch.object(Score, "SCORES_FILE_PATH", self.score_path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_raw(self, content, encoding="utf-8"):
        with open(self.score_path, "w", encoding=encoding, newline="") as f:
            f.write(content)

    def read_raw(self):
        with open(self.score_path, encoding="utf-8", newline="") as f:
            return f.read()

    def temp_dir_entries(self):
        return sorted(os.listdir(self.temp_dir))


@contextlib.contextmanager
def console(*answers):
    """Feed `answers` to input() and capture everything printed.

    Yields the StringIO holding the output. Running out of answers raises
    EOFError, just like a closed console would.
    """
    answers = list(answers)

    def fake_input(prompt=""):
        out.write(str(prompt))
        if not answers:
            raise EOFError("no more test input")
        value = answers.pop(0)
        out.write(f"{value}\n")
        return value

    out = io.StringIO()
    with mock.patch("builtins.input", side_effect=fake_input), \
            contextlib.redirect_stdout(out):
        yield out
