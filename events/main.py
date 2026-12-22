import os
import sys
import threading
from dataclasses import dataclass

from pika import ConnectionParameters

if __package__:
    from .chanels import Channel
    from .connection import Connection
    from .handlers.events import QueueHandlerProtocol
    from .listeners import Listener
else:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from events.chanels import Channel
    from events.connection import Connection
    from events.handlers.events import QueueHandlerProtocol
    from events.listeners import Listener


@dataclass
class StartResult:
    connection: Connection
    channel: Channel

    def start_queue(self, queue: list[str] | str) -> None:
        queues = [queue] if isinstance(queue, str) else queue
        for queue_name in queues:
            self.channel.queue_declare(queue_name)


def listen(queue_name: str, channel: Channel, handler: QueueHandlerProtocol):
    listener = Listener(channel, handler)
    listener.listen(queue_name)
    threading.Event().wait()


def start_from_env() -> StartResult:
    connection = Connection.from_env()
    return _start(connection)


def start_from_end(queue_name: str | None = None) -> StartResult:
    started = start_from_env()
    if queue_name is not None:
        started.start_queue(queue_name)
    return started


def start(connection_parameters: ConnectionParameters) -> StartResult:
    connection = Connection(connection_parameters=connection_parameters)
    return _start(connection)


def _start(connection: Connection) -> StartResult:
    connection.connect()
    channel = connection.channel()
    return StartResult(connection=connection, channel=channel)
