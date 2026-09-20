import tempfile
import unittest
from pathlib import Path

from portwait import Target, load_targets, wait


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def make_sleep(clock):
    def sleep(seconds):
        clock.now += seconds

    return sleep


class TargetParseTest(unittest.TestCase):
    def test_parses_host_and_port(self):
        target = Target.parse("127.0.0.1:5432")
        self.assertEqual((target.host, target.port), ("127.0.0.1", 5432))

    def test_bracketed_host_is_unwrapped(self):
        self.assertEqual(Target.parse("[::1]:80").host, "::1")

    def test_rejects_missing_port(self):
        with self.assertRaises(ValueError):
            Target.parse("localhost")

    def test_rejects_out_of_range_port(self):
        with self.assertRaises(ValueError):
            Target.parse("localhost:70000")


class LoadTargetsTest(unittest.TestCase):
    def test_skips_comments_and_blanks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "targets.txt"
            path.write_text("# fixtures\n\nlocalhost:5432\ncache:6379\n", encoding="utf-8")
            targets = load_targets(path)
        self.assertEqual([str(item) for item in targets], ["localhost:5432", "cache:6379"])

    def test_rejects_empty_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.txt"
            path.write_text("\n# nothing\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_targets(path)


class WaitTest(unittest.TestCase):
    def test_returns_first_success(self):
        clock = FakeClock()
        outcome = wait(
            Target("h", 1),
            timeout=5.0,
            clock=clock,
            sleep=make_sleep(clock),
            check=lambda target, connect_timeout: True,
        )
        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.attempts, 1)

    def test_succeeds_after_failures(self):
        clock = FakeClock()
        seen = {"n": 0}

        def check(target, connect_timeout):
            seen["n"] += 1
            return seen["n"] >= 3

        outcome = wait(
            Target("h", 1),
            timeout=10.0,
            interval=0.5,
            clock=clock,
            sleep=make_sleep(clock),
            check=check,
        )
        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.attempts, 3)

    def test_times_out_when_probe_fails(self):
        clock = FakeClock()
        outcome = wait(
            Target("h", 1),
            timeout=2.0,
            interval=0.5,
            clock=clock,
            sleep=make_sleep(clock),
            check=lambda target, connect_timeout: False,
        )
        self.assertFalse(outcome.ok)
        self.assertGreaterEqual(outcome.elapsed, 2.0)

    def test_rejects_bad_interval(self):
        with self.assertRaises(ValueError):
            wait(Target("h", 1), interval=0)


if __name__ == "__main__":
    unittest.main()
