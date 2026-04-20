"""Unit tests for the capacity edge detector defined in bot.py."""

from decimal import Decimal

from bot import EdgeDetector


def test_first_tick_above_threshold_fires() -> None:
    """At startup, capacity already above threshold should fire once."""
    detector = EdgeDetector(threshold=Decimal("50000"))
    assert detector.observe(Decimal("60000")) is True


def test_first_tick_below_threshold_does_not_fire() -> None:
    """At startup, capacity below threshold should stay silent."""
    detector = EdgeDetector(threshold=Decimal("50000"))
    assert detector.observe(Decimal("40000")) is False


def test_upward_crossing_fires_exactly_once() -> None:
    """Crossing from below to above fires once, then stays silent."""
    detector = EdgeDetector(threshold=Decimal("50000"))
    assert detector.observe(Decimal("40000")) is False
    assert detector.observe(Decimal("60000")) is True
    assert detector.observe(Decimal("60000")) is False
    assert detector.observe(Decimal("80000")) is False


def test_downward_crossing_resets_state() -> None:
    """Dropping below threshold re-arms the detector for the next crossing."""
    detector = EdgeDetector(threshold=Decimal("50000"))
    assert detector.observe(Decimal("60000")) is True  # startup fire
    assert detector.observe(Decimal("40000")) is False  # drop
    assert detector.observe(Decimal("60000")) is True  # re-fire


def test_exactly_at_threshold_counts_as_above() -> None:
    """Value equal to threshold is treated as capacity available."""
    detector = EdgeDetector(threshold=Decimal("50000"))
    assert detector.observe(Decimal("50000")) is True
