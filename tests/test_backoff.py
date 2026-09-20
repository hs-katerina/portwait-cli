import unittest

from backoff import Backoff


class BackoffTest(unittest.TestCase):
    def test_first_delay_is_interval(self):
        self.assertAlmostEqual(Backoff(interval=0.5).delay(0), 0.5)

    def test_delays_grow_geometrically(self):
        series = Backoff(interval=0.2, factor=2.0, cap=10.0).series(4)
        self.assertEqual(series, [0.2, 0.4, 0.8, 1.6])

    def test_cap_applies(self):
        self.assertEqual(Backoff(interval=1.0, factor=3.0, cap=5.0).delay(4), 5.0)

    def test_negative_attempt_rejected(self):
        with self.assertRaises(ValueError):
            Backoff().delay(-1)

    def test_negative_count_rejected(self):
        with self.assertRaises(ValueError):
            Backoff().series(-1)


if __name__ == "__main__":
    unittest.main()
