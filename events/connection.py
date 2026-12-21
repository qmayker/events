import os

import pika

from .chanels import Channel
from .exceptions import ConnectionError


def create_connection_parameters(
    host: str, port: int, username: str, password: str
) -> pika.ConnectionParameters:
    credentials = pika.PlainCredentials(username, password)
    return pika.ConnectionParameters(host=host, port=port, credentials=credentials)


def connection_parameters_from_env() -> pika.ConnectionParameters:
    return create_connection_parameters(
        host=os.getenv("MQ_HOST", "localhost"),
        port=int(os.getenv("MQ_PORT", "5672")),
        username=os.getenv("RABBITMQ_DEFAULT_USER", "qsite"),
        password=os.getenv("RABBITMQ_DEFAULT_PASS", "qsite"),
    )


class Connection:
    def __init__(
        self,
        connection_parameters: pika.ConnectionParameters,
    ):
        self.connection_parameters = connection_parameters
        self.connection = None

    def connect(self):
        self.connection = pika.Connection(self.connection_parameters)

    @classmethod
    def from_env(cls):
        return cls(connection_parameters_from_env())

    def close(self):
        if self.connection:
            self.connection.close()

    def channel(self) -> Channel:
        if not self.connection:
            raise ConnectionError(
                "Connection is not established. Call connect() first."
            )
        return Channel(self.connection.channel())

    def start_queue(self, queue_name: str):
        channel = self.channel()
        channel.queue_declare(queue_name)
        return channel
