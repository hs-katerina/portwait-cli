"""Wait for a TCP port to accept connections, with capped backoff."""

import argparse
import json
import socket
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from backoff import Backoff

DEFAULT_TIMEOUT = 30.0
DEFAULT_INTERVAL = 0.5
DEFAULT_CONNECT_TIMEOUT = 0.25


@dataclass(frozen=True)
class Target:
    """A host and port pair parsed from a host:port string."""

    host: str
    port: int

    @classmethod
    def parse(cls, raw: str) -> "Target":
        host, sep, port_text = raw.strip().rpartition(":")
        if not sep or not host:
            raise ValueError(f"expected host:port, got {raw!r}")
        if host.startswith("[") and host.endswith("]"):
            host = host[1:-1]
        try:
            port = int(port_text)
        except ValueError as exc:
            raise ValueError(f"port is not an integer: {port_text!r}") from exc
        if not 1 <= port <= 65535:
            raise ValueError(f"port out of range: {port}")
        return cls(host=host, port=port)

    def __str__(self) -> str:
        return f"{self.host}:{self.port}"


@dataclass(frozen=True)
class Outcome:
    """Result of waiting on one target."""

    ok: bool
    attempts: int
    elapsed: float

    def as_dict(self) -> dict:
        return {
            "ok": self.ok,
            "attempts": self.attempts,
            "elapsed": round(self.elapsed, 3),
        }


def load_targets(path) -> list[Target]:
    """Read host:port lines from a file, skipping blanks and # comments."""
    text = Path(path).read_text(encoding="utf-8")
    targets = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            targets.append(Target.parse(stripped))
        except ValueError as exc:
            raise ValueError(f"{path}:{number}: {exc}") from exc
    if not targets:
        raise ValueError(f"{path}: no targets found")
    return targets


def probe(target: Target, connect_timeout: float = DEFAULT_CONNECT_TIMEOUT) -> bool:
    """Open and immediately close a socket; report whether that succeeded."""
    try:
        with socket.create_connection((target.host, target.port), timeout=connect_timeout):
            return True
    except OSError:
        return False


def wait(
    target: Target,
    timeout: float = DEFAULT_TIMEOUT,
    interval: float = DEFAULT_INTERVAL,
    connect_timeout: float = DEFAULT_CONNECT_TIMEOUT,
    clock=time.monotonic,
    sleep=time.sleep,
    check=probe,
) -> Outcome:
    """Poll target until it accepts or the timeout budget is spent."""
    if interval <= 0:
        raise ValueError("interval must be positive")
    if timeout < 0:
        raise ValueError("timeout must be non-negative")
    backoff = Backoff(interval=interval)
    started = clock()
    attempts = 0
    while True:
        attempts += 1
        if check(target, connect_timeout):
            return Outcome(True, attempts, clock() - started)
        elapsed = clock() - started
        if elapsed >= timeout:
            return Outcome(False, attempts, elapsed)
        sleep(min(backoff.delay(attempts - 1), timeout - elapsed))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="portwait",
        description="Wait until a TCP port accepts connections.",
    )
    parser.add_argument("target", nargs="?", help="host:port to poll")
    parser.add_argument("--file", type=Path, help="read host:port targets from a file")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="overall budget in seconds")
    parser.add_argument("--interval", type=float, default=DEFAULT_INTERVAL, help="first backoff delay in seconds")
    parser.add_argument(
        "--connect-timeout",
        type=float,
        default=DEFAULT_CONNECT_TIMEOUT,
        help="per-attempt socket timeout in seconds",
    )
    parser.add_argument("--json", action="store_true", help="emit one JSON object per target")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.timeout < 0:
        parser.error("--timeout must be non-negative")
    if args.interval <= 0:
        parser.error("--interval must be positive")
    if args.connect_timeout <= 0:
        parser.error("--connect-timeout must be positive")
    try:
        targets = load_targets(args.file) if args.file else [Target.parse(args.target or "")]
    except ValueError as exc:
        parser.error(str(exc))
    exit_code = 0
    for target in targets:
        outcome = wait(
            target,
            timeout=args.timeout,
            interval=args.interval,
            connect_timeout=args.connect_timeout,
        )
        if not outcome.ok:
            exit_code = 1
        if args.json:
            payload = {"target": str(target), **outcome.as_dict()}
            print(json.dumps(payload, sort_keys=True))
        elif outcome.ok:
            print(f"{target} accepted after {outcome.attempts} attempt(s) in {outcome.elapsed:.2f}s")
        else:
            print(f"{target} did not accept within {args.timeout:.2f}s", file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
