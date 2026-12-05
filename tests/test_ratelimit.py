import math

import pytest

from quorum.ratelimit import (
    RATE_WITH_KEY,
    RATE_WITHOUT_KEY,
    TOKEN_TOLERANCE,
    TokenBucket,
    bucket_for,
)

# The longest test here sleeps 31 times. A limiter that loops would otherwise
# grow the sleep list until the kernel kills the run, so the fake fails fast.
MAX_FAKE_SLEEPS = 1000


class FakeTime:
    def __init__(self, frozen: bool = False) -> None:
        self.now = 0.0
        self.frozen = frozen
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        if len(self.sleeps) >= MAX_FAKE_SLEEPS:
            raise AssertionError(
                f"rate limiter slept more than {MAX_FAKE_SLEEPS} times; "
                f"last request was {seconds!r} seconds, which suggests an unbounded loop"
            )
        self.sleeps.append(seconds)
        if not self.frozen:
            self.now += seconds


def test_rate_depends_on_api_key():
    assert bucket_for(None).rate == RATE_WITHOUT_KEY == 3
    assert bucket_for("f" * 36).rate == RATE_WITH_KEY == 10


@pytest.mark.parametrize("rate", [RATE_WITHOUT_KEY, RATE_WITH_KEY])
def test_full_second_of_calls_does_not_wait(rate):
    time = FakeTime()
    bucket = TokenBucket(rate, clock=time.clock, sleep=time.sleep)
    for _ in range(int(rate)):
        bucket.acquire()
    assert time.sleeps == []


def test_eleventh_call_blocks_instead_of_erroring():
    time = FakeTime()
    bucket = TokenBucket(RATE_WITH_KEY, clock=time.clock, sleep=time.sleep)
    for _ in range(10):
        bucket.acquire()
    bucket.acquire()
    assert time.sleeps and time.now == pytest.approx(0.1)


def test_fourth_call_without_key_blocks():
    time = FakeTime()
    bucket = TokenBucket(RATE_WITHOUT_KEY, clock=time.clock, sleep=time.sleep)
    for _ in range(4):
        bucket.acquire()
    assert time.now == pytest.approx(1 / 3)


def test_sustained_rate_never_exceeds_limit():
    time = FakeTime()
    bucket = TokenBucket(RATE_WITH_KEY, clock=time.clock, sleep=time.sleep)
    for _ in range(41):
        bucket.acquire()
    # 10 calls ride the initial burst, the other 31 each wait a tenth of a second.
    assert time.now == pytest.approx(3.1)


def test_shortfall_within_tolerance_does_not_sleep():
    time = FakeTime()
    bucket = TokenBucket(RATE_WITH_KEY, clock=time.clock, sleep=time.sleep)
    for _ in range(10):
        bucket.acquire()
    # Lands the refill a rounding error short of one token, the case that once
    # made acquire spin on sleeps of about 2e-17 seconds.
    time.now = (1.0 - TOKEN_TOLERANCE / 10) / RATE_WITH_KEY
    bucket.acquire()
    assert time.sleeps == []


def test_shortfall_beyond_tolerance_sleeps_once():
    time = FakeTime()
    bucket = TokenBucket(RATE_WITH_KEY, clock=time.clock, sleep=time.sleep)
    for _ in range(10):
        bucket.acquire()
    time.now = 0.05
    bucket.acquire()
    assert time.sleeps == [pytest.approx(0.05)]


def test_guard_fires_when_sleep_does_not_advance_clock():
    # A sleep that lets no time pass is the general form of the rounding bug.
    # The 11th and 12th calls each owe one more token; the 13th would have to
    # wait three token intervals, which no correct bucket ever asks for.
    time = FakeTime(frozen=True)
    bucket = TokenBucket(RATE_WITH_KEY, clock=time.clock, sleep=time.sleep)
    for _ in range(12):
        bucket.acquire()
    with pytest.raises(RuntimeError, match="impossible wait"):
        bucket.acquire()
    assert len(time.sleeps) == 2


@pytest.mark.parametrize("rate", [0.0, -1.0, math.nan, math.inf])
def test_rate_that_cannot_produce_a_finite_wait_is_rejected(rate):
    with pytest.raises(ValueError, match="positive finite"):
        TokenBucket(rate)


def test_fake_time_refuses_unbounded_sleeps():
    time = FakeTime(frozen=True)
    for _ in range(MAX_FAKE_SLEEPS):
        time.sleep(0.0)
    with pytest.raises(AssertionError, match="unbounded loop"):
        time.sleep(0.0)
