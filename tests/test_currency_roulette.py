import unittest
from decimal import Decimal
from unittest import mock

import requests

import CurrencyRouletteGame as crg
from tests.helpers import console


def fake_response(json_data=None, status=200, json_error=None):
    response = mock.Mock()
    response.status_code = status
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(f"{status}")
    else:
        response.raise_for_status.return_value = None
    if json_error:
        response.json.side_effect = json_error
    else:
        response.json.return_value = json_data
    return response


class RateTests(unittest.TestCase):
    def rate(self, **kwargs):
        with mock.patch("CurrencyRouletteGame.requests.get",
                        return_value=fake_response(**kwargs)) as get:
            value = crg.get_usd_to_ils_rate()
        get.assert_called_once()
        self.assertIn("timeout", get.call_args.kwargs)
        return value

    def test_valid_rate(self):
        self.assertEqual(self.rate(json_data={"rates": {"ILS": 3.71}}), 3.71)

    def test_failures_raise_rate_unavailable(self):
        cases = {
            "http error": dict(status=503),
            "not json": dict(json_error=ValueError("bad json")),
            "no rates": dict(json_data={"oops": 1}),
            "no ILS": dict(json_data={"rates": {"EUR": 0.9}}),
            "json is a list": dict(json_data=[1, 2]),
            "rate is null": dict(json_data={"rates": {"ILS": None}}),
            "rate is text": dict(json_data={"rates": {"ILS": "abc"}}),
            "rate is zero": dict(json_data={"rates": {"ILS": 0}}),
            "rate is negative": dict(json_data={"rates": {"ILS": -3.7}}),
            "rate is bool": dict(json_data={"rates": {"ILS": True}}),
        }
        for label, kwargs in cases.items():
            with self.subTest(label):
                with self.assertRaises(crg.RateUnavailableError):
                    self.rate(**kwargs)

    def test_network_errors_raise_rate_unavailable(self):
        for error in (requests.ConnectionError("down"),
                      requests.Timeout("slow")):
            with self.subTest(error=type(error).__name__):
                with mock.patch("CurrencyRouletteGame.requests.get",
                                side_effect=error):
                    with self.assertRaises(crg.RateUnavailableError):
                        crg.get_usd_to_ils_rate()


class MoneyIntervalTests(unittest.TestCase):
    def test_interval_per_difficulty(self):
        t = Decimal("37.10")
        expected = {1: 4, 2: 3, 3: 2, 4: 1, 5: 0}
        for difficulty, margin in expected.items():
            self.assertEqual(crg.get_money_interval(difficulty, t),
                             (t - margin, t + margin))

    def test_to_money_rounds_half_up(self):
        self.assertEqual(crg.to_money(Decimal("1.005")), Decimal("1.01"))
        self.assertEqual(crg.to_money(Decimal("1.004")), Decimal("1.00"))
        self.assertEqual(crg.to_money(3.7), Decimal("3.70"))


class CurrencyInputTests(unittest.TestCase):
    def test_reprompts_on_invalid(self):
        bad = ["", "abc", "-1", "NaN", "Infinity", "-0.01", "1,000"]
        with console(*bad, "12.5") as out:
            guess = crg.get_guess_from_user(10)
        self.assertEqual(guess, Decimal("12.5"))
        self.assertEqual(out.getvalue().count("How many ILS"), len(bad) + 1)

    def test_accepts_zero_and_integers(self):
        with console("0"):
            self.assertEqual(crg.get_guess_from_user(1), Decimal("0"))
        with console(" 37 "):
            self.assertEqual(crg.get_guess_from_user(1), Decimal("37"))


class CurrencyPlayTests(unittest.TestCase):
    """10 USD at a rate of 3.71 is exactly 37.10 ILS."""

    def play(self, difficulty, answer, rate=3.71, usd=10):
        with mock.patch("CurrencyRouletteGame.random.randint", return_value=usd), \
                mock.patch("CurrencyRouletteGame.get_usd_to_ils_rate",
                           return_value=rate), \
                console(answer) as out:
            result = crg.play(difficulty)
        return result, out.getvalue()

    def test_boundaries_count_as_wins_every_difficulty(self):
        for difficulty in range(1, 6):
            margin = Decimal(5 - difficulty)
            lower = Decimal("37.10") - margin
            upper = Decimal("37.10") + margin
            with self.subTest(difficulty=difficulty):
                self.assertIs(self.play(difficulty, str(lower))[0], True)
                self.assertIs(self.play(difficulty, str(upper))[0], True)
                self.assertIs(self.play(difficulty, str(lower - Decimal("0.01")))[0], False)
                self.assertIs(self.play(difficulty, str(upper + Decimal("0.01")))[0], False)

    def test_difficulty_five_needs_exact_value(self):
        self.assertIs(self.play(5, "37.10")[0], True)
        self.assertIs(self.play(5, "37.1")[0], True)
        self.assertIs(self.play(5, "37.11")[0], False)

    def test_loss_message_shows_range(self):
        result, output = self.play(3, "100")
        self.assertIs(result, False)
        self.assertIn("35.10 to 39.10", output)

    def test_rate_failure_propagates(self):
        with mock.patch("CurrencyRouletteGame.get_usd_to_ils_rate",
                        side_effect=crg.RateUnavailableError("down")), \
                console() as out:
            with self.assertRaises(crg.RateUnavailableError):
                crg.play(3)
        # The player isn't asked to guess when there is no rate.
        self.assertNotIn("How many ILS", out.getvalue())

    def test_usd_amount_range(self):
        with mock.patch("CurrencyRouletteGame.random.randint",
                        return_value=1) as randint, \
                mock.patch("CurrencyRouletteGame.get_usd_to_ils_rate",
                           return_value=3.71), \
                console("3.71"):
            crg.play(5)
        randint.assert_called_once_with(1, 100)


if __name__ == "__main__":
    unittest.main()
