from collections.abc import Callable
from dataclasses import dataclass
from logging import getLogger
from typing import Any, Protocol

from events.exceptions import NackMessageError
from events.formatters import format_bytes_to_message
from events.messages import Event, Message
from events.registry import EventRegistry

from .messages import EventHandler

logger = getLogger(__name__)


@dataclass
class MessageData:
    ch: any
    method: any
    properties: any

    def ack(self):
        self.ch.basic_ack(delivery_tag=self.method.delivery_tag)

    def nack(self):
        self.ch.basic_nack(delivery_tag=self.method.delivery_tag, requeue=True)


class QueueHandlerProtocol(Protocol):
    def handle(self, message_data: MessageData, message: bytes) -> None: ...


class QueueMessageHandler:
    formatter: Callable[[bytes, EventRegistry], Message[Event]] = staticmethod(
        format_bytes_to_message
    )

    def __init__(self, registry: EventRegistry):
        self.registry = registry

    def format_message(self, message: bytes) -> Message[Event]:
        return self.formatter(message, self.registry)

    def _handle(
        self,
        handlers: list[type[EventHandler[Any]]],
        event_data: Event,
    ) -> None:
        for handler_class in handlers:
            if not isinstance(event_data, handler_class.event_type):
                raise TypeError(
                    f"{handler_class.__name__} expects "
                    f"{handler_class.event_type.__name__}, "
                    f"received {type(event_data).__name__}"
                )
            handler_class(event_data).handle()

    def handle(self, message_data: MessageData, message: bytes) -> None:
        try:
            formatted_message = self.format_message(message)
            event = formatted_message.content
            handlers = self.registry.get_handlers(event.event_name)
            if not handlers:
                logger.warning("No handlers found for event: %s", event.event_name)
                message_data.nack()
                return

            logger.info("Received event: %s", event.event_name)
            self._handle(handlers, event)
        except NackMessageError:
            message_data.nack()
            return
        except Exception:
            logger.exception("Error handling event")
            message_data.nack()
            return

        message_data.ack()
