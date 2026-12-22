from abc import ABC, abstractmethod

from events.exceptions import NackMessageError
from events.messages import Event


class EventHandler[E: Event](ABC):
    event_name: str
    event_type: type[E]

    def __init__(self, data: E):
        self.data = data

    @abstractmethod
    def handle(self): ...

    def nack(self):
        raise NackMessageError()
