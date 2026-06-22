"""
File for Factory to create event handlers.
"""

# Import internal modules
from src.events.bus import InProcessEventBus


def make_event_bus() -> InProcessEventBus:
    """
    Factory function to create an instance of the InProcessEventBus.

    :return: An instance of InProcessEventBus.
    """

    return InProcessEventBus()
