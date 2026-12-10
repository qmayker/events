from .handlers.messages import EventHandler


class EventRegistry:
    def __init__(self):
        self._registry = {}

    def register(self, handler: EventHandler):
        if handler.event_name not in self._registry:
            self._registry[handler.event_name] = []
        self._registry[handler.event_name].append(handler)

    def get_handlers(self, event_name: str) -> list[EventHandler]:
        return self._registry.get(event_name, [])
