"""Capped geometric backoff used by the port waiter."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Backoff:
    """Delay sequence that starts at interval and stops growing at cap."""

    interval: float = 0.5
    factor: float = 1.6
    cap: float = 5.0

    def delay(self, attempt: int) -> float:
        """Return the pause before attempt + 1, clamped to the ceiling."""
        if attempt < 0:
            raise ValueError("attempt must be non-negative")
        return min(self.interval * (self.factor ** attempt), self.cap)

    def series(self, count: int) -> list[float]:
        """Return the first count delays as a list, useful for inspection."""
        if count < 0:
            raise ValueError("count must be non-negative")
        return [self.delay(index) for index in range(count)]
