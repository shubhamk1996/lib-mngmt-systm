"""Slows down password guessing. Kept in memory, so each server process counts on its own."""

import time
from threading import Lock


class LoginLimiter:
    def __init__(self, max_attempts: int = 5, window_seconds: int = 60, clock=time.monotonic):
        self.max_attempts = max_attempts
        self.window = window_seconds
        self.clock = clock
        self._attempts: dict[tuple[str, str], list[float]] = {}
        self._lock = Lock()

    def allow(self, key: tuple[str, str]) -> bool:
        """Counts this attempt and says whether it may go ahead."""
        with self._lock:
            now = self.clock()
            for other in [k for k, v in self._attempts.items() if now - v[-1] >= self.window]:
                del self._attempts[other]
            recent = [t for t in self._attempts.get(key, []) if now - t < self.window]
            if len(recent) >= self.max_attempts:
                return False
            self._attempts[key] = [*recent, now]
            return True

    def reset(self, key: tuple[str, str]) -> None:
        with self._lock:
            self._attempts.pop(key, None)


login_limiter = LoginLimiter()
