import os
import sys
import threading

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


def listen(queue_name: str, channel: Channel, handler: QueueHandlerProtocol):
    listener = Listener(channel, handler)
    listener.listen(queue_name)
    threading.Event().wait()


def start_from_end(queue_name: str) -> Channel:
    connection = Connection.from_env()
    return _start(connection, queue_name)


def start(queue_name: str, connection_parameters: ConnectionParameters) -> Channel:
    connection = Connection(connection_parameters=connection_parameters)
    return _start(connection, queue_name)


def _start(connection: Connection, queue_name: str) -> Channel:
    connection.connect()
    channel = connection.start_queue(queue_name)
    return channel
