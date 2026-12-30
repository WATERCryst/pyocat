from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

from ._types import UtcDateTime


class EventCategory(StrEnum):
    UNKNOWN = "unknown"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class EventResponse(BaseModel):
    """
    Represents an event.

    Attributes
    ----------
    event_id : StrictInt | None
        Identifies the type of the event.
    category : EventCategory | None
        The event category.
    title : str | None
        Event summary.
    description : str | None
        Detailed description.
    timestamp : UtcDateTime | None
        UTC date time of the event.
    """

    model_config = ConfigDict(
        serialize_by_alias=True, validate_by_name=True, validate_by_alias=True
    )

    event_id: Annotated[StrictInt | None, Field(alias="eventId")] = None

    category: Annotated[EventCategory | None, Field(alias="category")] = None

    title: Annotated[str | None, Field(alias="title")] = None

    description: Annotated[str | None, Field(alias="description")] = None

    timestamp: Annotated[UtcDateTime | None, Field(alias="timestamp")] = None

    raw_category: str | None = Field(default=None, exclude=True, repr=False)

    @model_validator(mode="before")
    @classmethod
    def _preserve_unknown(cls, data: object) -> object:
        """Keep new wire codes without inventing a known device state."""
        if not isinstance(data, dict):
            return data
        value = data.get("category")
        if isinstance(value, str) and value not in EventCategory.__members__.values():
            data = dict(data)
            data["raw_category"] = value
            data["category"] = EventCategory.UNKNOWN
        return data
