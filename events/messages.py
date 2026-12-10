from dataclasses import dataclass
from typing import TypedDict


class EventDict(TypedDict):
    event_name: str
    data: list


@dataclass
class Message:
    sender: str
    content: EventDict
