import logging
import re
import unittest
from unittest import mock

import MainScores
from tests.helpers import TempScoreFileTestCase

SCORE_RE = re.compile(r'<span id="score"([^>]*)>(.*?)</span>', re.S)


class ScoreServerTests(TempScoreFileTestCase):
    def setUp(self):
        super().setUp()
        self.client = MainScores.app.test_client()
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)

    def get(self, path="/"):
        response = self.client.get(path)
        body = response.get_data(as_text=True)
        match = SCORE_RE.search(body)
        attrs, value = (match.group(1), match.group(2).strip()) if match else (None, None)
        return response, body, attrs, value

    def test_valid_score_page(self):
        self.write_raw("34\n")
        response, body, attrs, value = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(value, "34")
        self.assertNotIn("color", attrs)
        self.assertTrue(body.lstrip().startswith("<!DOCTYPE html>"))
        self.assertIn("<title>Scores Game</title>", body)
        self.assertEqual(body.count('id="score"'), 1)
        self.assertTrue(response.content_type.startswith("text/html"))
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_zero_and_large_scores(self):
        for content in ("0", "999999999999"):
            with self.subTest(content=content):
                self.write_raw(content)
                self.assertEqual(self.get()[3], content)

    def test_reads_fresh_on_every_request(self):
        for value in ("8", "19", "39"):
            self.write_raw(value)
            self.assertEqual(self.get()[3], value)

    def test_error_cases(self):
        cases = {
            "missing": (None, "No score has been saved yet"),
            "empty": ("", "not valid"),
            "text": ("abc", "not valid"),
            "negative": ("-5", "not valid"),
            "decimal": ("1.5", "not valid"),
            "html": ("<script>alert(1)</script>", "not valid"),
        }
        for label, (content, message) in cases.items():
            with self.subTest(label):
                if content is not None:
                    self.write_raw(content)
                response, body, attrs, value = self.get()
                self.assertEqual(response.status_code, 500)
                self.assertIn("color:red", attrs)
                self.assertIn(message, value)
                self.assertNotRegex(value, r"\d")
                self.assertIn("<title>Scores Game</title>", body)
                self.assertNotIn(self.temp_dir, body)
                self.assertNotIn("Scores.txt", body)
                self.assertNotIn("<script>", body)

    def test_unreadable_file(self):
        self.write_raw("10")
        with mock.patch("builtins.open", side_effect=PermissionError("no")):
            response, _body, _attrs, value = self.get()
        self.assertEqual(response.status_code, 500)
        self.assertIn("could not be read", value)

    def test_unexpected_error_is_still_a_clean_500(self):
        with mock.patch.object(MainScores.Score, "read_score",
                               side_effect=RuntimeError("secret detail")):
            response, body, _attrs, value = self.get()
        self.assertEqual(response.status_code, 500)
        self.assertIn("unavailable", value)
        self.assertNotIn("secret detail", body)

    def test_service_never_writes_the_file(self):
        self.get()
        self.assertEqual(self.temp_dir_entries(), [])

    def test_other_methods_and_paths(self):
        self.write_raw("5")
        self.assertEqual(self.client.post("/").status_code, 405)
        self.assertEqual(self.client.get("/nope").status_code, 404)
        self.assertEqual(self.client.head("/").status_code, 200)


if __name__ == "__main__":
    unittest.main()
