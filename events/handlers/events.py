from collections.abc import Callable
from dataclasses import dataclass
from logging import getLogger
from typing import Protocol

from events.exceptions import NackMessageError
from events.formatters import format_bytes_to_message
from events.messages import Message
from events.registry import EventRegistry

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
    formatter: Callable[[bytes], Message] = staticmethod(format_bytes_to_message)

    def __init__(self, registry: EventRegistry):
        self.registry = registry

    def format_message(self, message: bytes) -> Message:
        return self.formatter(message)

    def _handle(
        self,
        handlers: list[Callable],
        message_data: MessageData,
        event_data: Message,
    ) -> None:
        for handler_class in handlers:
            try:
                handler_class(event_data.content).handle()
            except NackMessageError:
                message_data.nack()
                raise
            except Exception as e:
                logger.error("Error handling event: %s", e)
                raise

    def handle(self, message_data: MessageData, message: bytes) -> None:
        formatted_message = self.format_message(message)

        handlers = self.registry.get_handlers(formatted_message.content["event_name"])
        if not handlers:
            logger.warning(
                "No handlers found for event: %s",
                formatted_message.content["event_name"],
            )
            message_data.nack()
            return

        logger.info("Received event: %s", formatted_message.content["event_name"])

        try:
            self._handle(handlers, message_data, formatted_message)
        except NackMessageError:
            return
        except Exception:
            message_data.nack()
            return

        message_data.ack()
