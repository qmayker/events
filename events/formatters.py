from dataclasses import asdict
from json import dumps, loads

from .messages import Message


def format_message_to_bytes(message: Message) -> bytes:
    message_dict = asdict(message)
    return bytes(dumps(message_dict), "utf-8")


def format_bytes_to_message(message_bytes: bytes) -> Message:
    message_dict = loads(message_bytes.decode("utf-8"))
    return Message(**message_dict)
