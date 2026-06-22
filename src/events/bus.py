"""
File for Abstract Class for Event Bus.

The EventBus defines the interface for publishing and subscribing to events.

The InProcessEventBus is a simple implementation of the EventBus that runs in-process. It maintains a dictionary of event types to lists of handlers, and when an event is published, it calls all the handlers for that event type.
"""

# Import external libraries
import asyncio
from abc import ABC, abstractmethod
from collections.abc import Callable

# Import internal modules
from src.events.base import BaseEvent


class EventBus(ABC):
    """
    Abstract class for Event Bus.
    """

    @abstractmethod
    async def publish(
        self,
        event: BaseEvent,
    ) -> None:
        """
        Abstract method to publish an event to the event bus.

        :param event: The event to be published.
        """

    @abstractmethod
    def subscribe(
        self,
        event_type: type[BaseEvent],
        handler: Callable,
    ) -> None:
        """
        Abstract method to subscribe to an event from the event bus.

        :param event_type: The event type to subscribe to.
        :param handler: The handler to be called when the event is published.
        """

    @abstractmethod
    async def start(self) -> None:
        """
        Abstract method to start the event bus.
        """

    @abstractmethod
    async def stop(self) -> None:
        """
        Abstract method to stop the event bus.
        """


class InProcessEventBus(EventBus):
    """
    In-process implementation of EventBus.

    This implementation maintains a dictionary of event types to lists of handlers. When an event is published, it calls all the handlers for that event type.
    """

    def __init__(self) -> None:
        """
        Initialize the in-process event bus.
        """

        # Dictionary to hold event types and their corresponding handlers
        self._subscribers: dict[type, list[Callable]] = {}

    def subscribe(
        self,
        event_type: type[BaseEvent],
        handler: Callable,
    ) -> None:
        """
        Subscribe a handler to an event type.

        :param event_type: The event type to subscribe to.
        :param handler: The handler to be called when the event is published.
        """

        # Init the list of handlers for the event type if it doesn't exist
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []

        # Append the handler to list of handlers for the event type
        self._subscribers[event_type].append(handler)

    async def publish(
        self,
        event: BaseEvent,
    ) -> None:
        """
        Publish an event to all subscribed handlers.

        :param event: The event to be published.
        """

        # Get the list of handlers for the event type
        handlers = self._subscribers.get(type(event), [])

        # Run all handlers concurrently
        await asyncio.gather(*[handler(event) for handler in handlers])

    async def start(self) -> None:
        """
        Start the in-process event bus. No-op for in-process implementation.
        """

        pass

    async def stop(self) -> None:
        """
        Stop the in-process event bus. No-op for in-process implementation.
        """

        pass
