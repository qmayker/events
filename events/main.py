import os
import sys
import threading
from logging import INFO, basicConfig

from pika import ConnectionParameters

if __package__:
    from .chanels import Channel
    from .connection import Connection, create_connection_parameters
    from .handlers.events import QueueHandlerProtocol
    from .listeners import Listener
else:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from events.chanels import Channel
    from events.connection import Connection, create_connection_parameters
    from events.handlers import QueueMessageHandler
    from events.handlers.events import QueueHandlerProtocol
    from events.listeners import Listener
    from events.registry import EventRegistry
    from events.test import (
        EventCreatedHandler,
        EventDeletedHandler,
        LogTestEventHandler,
        NackTestEventHandler,
    )


def connection_parameters_from_env() -> ConnectionParameters:
    return create_connection_parameters(
        host=os.getenv("MQ_HOST", "localhost"),
        port=int(os.getenv("MQ_PORT", "5672")),
        username=os.getenv("RABBITMQ_DEFAULT_USER", "qsite"),
        password=os.getenv("RABBITMQ_DEFAULT_PASS", "qsite"),
    )


def listen(queue_name: str, channel: Channel, handler: QueueHandlerProtocol):
    listener = Listener(channel, handler)
    listener.listen(queue_name)
    threading.Event().wait()


def start(queue_name: str, connection_parameters: ConnectionParameters) -> Channel:
    connection = Connection(connection_parameters=connection_parameters)
    connection.connect()
    channel = connection.start_queue(queue_name)
    return channel



