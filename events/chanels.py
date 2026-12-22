from collections.abc import Sequence
from typing import Any

from pika.channel import Channel as PikaChannel

from .formatters import format_message_to_bytes
from .messages import Message


class Channel:
    durable: bool = True

    def __init__(self, pika_channel: PikaChannel):
        self.pika_channel = pika_channel

    def queue_declare(self, queue_name: str):
        self.pika_channel.queue_declare(queue=queue_name, durable=self.durable)

    def publish(self, queue_name: str, message: Message[Any]):
        body = format_message_to_bytes(message)
        self.pika_channel.basic_publish(exchange="", routing_key=queue_name, body=body)

    def publish_messages(self, queue_name: str, messages: Sequence[Message[Any]]):
        for message in messages:
            self.publish(queue_name, message)
