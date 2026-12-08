import unittest

from portwait import Outcome, main


class MainTest(unittest.TestCase):
    def test_rejects_bad_target(self):
        with self.assertRaises(SystemExit) as ctx:
            main(["localhost", "--timeout", "1"])
        self.assertEqual(ctx.exception.code, 2)

    def test_rejects_negative_timeout(self):
        with self.assertRaises(SystemExit) as ctx:
            main(["localhost:80", "--timeout", "-1"])
        self.assertEqual(ctx.exception.code, 2)

    def test_outcome_dict_rounds_elapsed(self):
        payload = Outcome(True, 3, 1.23456).as_dict()
        self.assertEqual(payload, {"ok": True, "attempts": 3, "elapsed": 1.235})


if __name__ == "__main__":
    unittest.main()
