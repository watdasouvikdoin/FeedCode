from app.services.rate_limit import SlidingWindowRateLimiter


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_allows_up_to_limit_then_blocks_until_window_passes():
    clock = Clock()
    limiter = SlidingWindowRateLimiter(2, 60, clock=clock)
    assert limiter.hit("u1") is None
    clock.now += 10
    assert limiter.hit("u1") is None
    assert limiter.hit("u1") == 50  # first hit expires at t=1060
    assert limiter.hit("u2") is None  # other users unaffected
    clock.now += 50
    assert limiter.hit("u1") is None


def test_reset():
    limiter = SlidingWindowRateLimiter(1, 60)
    limiter.hit("u")
    limiter.reset()
    assert limiter.hit("u") is None
