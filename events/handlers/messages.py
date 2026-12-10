from abc import ABC, abstractmethod

from events.exceptions import NackMessageError
from events.messages import EventDict


class EventHandler(ABC):
    event_name: str

    def __init__(self, data: EventDict):
        self.data = data

    @abstractmethod
    def handle(self): ...

    def nack(self):
        raise NackMessageError()
