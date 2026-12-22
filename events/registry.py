from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from .messages import Event

if TYPE_CHECKING:
    from .handlers.messages import EventHandler


class EventRegistry:
    def __init__(self):
        self._registry: dict[str, list[type[EventHandler[Any]]]] = {}
        self._event_types: dict[str, type[Event]] = {}

    def register_event(self, event_type: type[Event]) -> None:
        name = event_type.__name__
        if event_type.model_fields["data"].annotation is BaseModel:
            raise ValueError(f"{name}.data must specify a concrete Pydantic model")
        existing = self._event_types.get(name)
        if existing is not None and existing is not event_type:
            raise ValueError(f"Event type name already registered: {name}")
        self._event_types[name] = event_type

    def get_event_type(self, name: str) -> type[Event]:
        try:
            return self._event_types[name]
        except KeyError as exc:
            raise ValueError(f"Unknown event type: {name}") from exc

    def register(self, handler: type[EventHandler[Any]]) -> None:
        self.register_event(handler.event_type)
        if handler.event_name not in self._registry:
            self._registry[handler.event_name] = []
        self._registry[handler.event_name].append(handler)

    def get_handlers(self, event_name: str) -> list[type[EventHandler[Any]]]:
        return self._registry.get(event_name, [])
