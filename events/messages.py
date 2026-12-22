from pydantic import BaseModel, ConfigDict, SerializeAsAny


class TextData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str


class DictData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    data: dict


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_name: str
    data: SerializeAsAny[BaseModel]


class TextEvent(Event):
    model_config = ConfigDict(extra="forbid")

    data: TextData


class DictEvent(Event):
    model_config = ConfigDict(extra="forbid")

    data: DictData


class Message[E: Event](BaseModel):
    model_config = ConfigDict(extra="forbid")

    sender: str
    content: SerializeAsAny[E]
