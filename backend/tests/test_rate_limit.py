from app.core.rate_limit import LoginLimiter


def test_blocks_after_limit_then_recovers():
    now = [0.0]
    limiter = LoginLimiter(max_attempts=3, window_seconds=60, clock=lambda: now[0])
    key = ("admin", "admin")
    assert [limiter.allow(key) for _ in range(4)] == [True, True, True, False]
    assert limiter.allow(("user", "someone"))
    now[0] = 61
    assert limiter.allow(key)


def test_successful_login_clears_the_count():
    limiter = LoginLimiter(max_attempts=1)
    key = ("user", "a")
    assert limiter.allow(key)
    limiter.reset(key)
    assert limiter.allow(key)
