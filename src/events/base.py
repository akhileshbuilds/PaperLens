"""
File for Base Event class. All events should inherit from this class. It provides a unique event ID and timestamp for each event.
"""

# Import external libraries
import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, Field


class BaseEvent(BaseModel):
    """
    Base class for all events.
    """

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    event_type: str  # set by each subclass via Field(default="paper.ingested")
