from .chanels import Channel
from .handlers.events import MessageData, QueueHandlerProtocol


class Listener:
    def __init__(self, channel: Channel, handler: QueueHandlerProtocol):
        self.channel = channel
        self.handler = handler

    def listen(self, queue_name: str):
        self.channel.pika_channel.basic_consume(
            queue=queue_name, on_message_callback=self._on_message, auto_ack=False
        )

    def _on_message(self, ch, method, properties, body):
        message_data = MessageData(ch=ch, method=method, properties=properties)
        self.handler.handle(message_data, body)
