"""
Unit tests for InProcessEventBus.
Tests cover subscribe/publish, multiple handlers, no-subscriber safety,
handler receiving correct event data, and start/stop no-ops.
"""

# Import standard library
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

# Import internal modules
from src.events.bus import InProcessEventBus
from src.events.types import PaperIngested


# ── Fixtures ──────────────────────────────────────────────────────────────────
@pytest.fixture
def bus() -> InProcessEventBus:
    return InProcessEventBus()


@pytest.fixture
def sample_event() -> PaperIngested:
    return PaperIngested(
        paper_id=uuid4(),
        s2_paper_id="abc123",
        has_pdf=False,
        title="Attention Is All You Need",
    )


# ── Tests ─────────────────────────────────────────────────────────────────────
async def test_subscribe_and_publish_calls_handler(bus, sample_event):
    handler = AsyncMock()
    bus.subscribe(PaperIngested, handler)
    await bus.publish(sample_event)
    handler.assert_called_once_with(sample_event)


async def test_multiple_subscribers_all_called(bus, sample_event):
    handler_a = AsyncMock()
    handler_b = AsyncMock()
    bus.subscribe(PaperIngested, handler_a)
    bus.subscribe(PaperIngested, handler_b)
    await bus.publish(sample_event)
    handler_a.assert_called_once_with(sample_event)
    handler_b.assert_called_once_with(sample_event)


async def test_publish_with_no_subscribers_does_not_raise(bus, sample_event):
    await bus.publish(sample_event)  # must not raise


async def test_handler_receives_correct_event_data(bus):
    captured: list[PaperIngested] = []

    async def capturing_handler(event: PaperIngested) -> None:
        captured.append(event)

    event = PaperIngested(
        paper_id=uuid4(),
        s2_paper_id="xyz789",
        has_pdf=True,
        title="BERT",
        year=2019,
    )
    bus.subscribe(PaperIngested, capturing_handler)
    await bus.publish(event)

    assert len(captured) == 1
    assert captured[0].s2_paper_id == "xyz789"
    assert captured[0].year == 2019


async def test_start_is_noop(bus):
    await bus.start()  # must not raise


async def test_stop_is_noop(bus):
    await bus.stop()  # must not raise
