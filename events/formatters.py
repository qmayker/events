from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict, ValidationError

from .exceptions import EventValidationError
from .messages import Event, Message

if TYPE_CHECKING:
    from .registry import EventRegistry


class _WireMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sender: str
    event_type: str
    content: dict[str, Any]


def format_message_to_bytes(message: Message[Any]) -> bytes:
    wire_message = _WireMessage(
        sender=message.sender,
        event_type=type(message.content).__name__,
        content=message.content.model_dump(mode="json"),
    )
    return wire_message.model_dump_json().encode("utf-8")


def format_bytes_to_message(
    message_bytes: bytes, registry: EventRegistry
) -> Message[Event]:
    try:
        wire_message = _WireMessage.model_validate_json(message_bytes)
        event_type = registry.get_event_type(wire_message.event_type)
        event = event_type.model_validate(wire_message.content)
        return Message[Event](sender=wire_message.sender, content=event)
    except (ValidationError, ValueError) as exc:
        raise EventValidationError(f"Failed to format bytes to message: {exc}") from exc
