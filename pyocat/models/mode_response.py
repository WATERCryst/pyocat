from enum import StrEnum
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    model_validator,
)


class ModeId(StrEnum):
    UNKNOWN = "unknown"
    START_UP = "start_up"
    ERROR_MODE = "error_mode"
    FAIL_SAFE = "fail_safe"
    LEAKAGE_PROTECTION = "leakage_protection"
    MANUAL_CONTROL = "manual_control"
    RINSE = "rinse"
    SELF_TEST = "self_test"
    THERMAL_DISINFECTION = "thermal_disinfection"
    UPDATE = "update"
    WATER_OFF = "water_off"
    WATER_TREATMENT = "water_treatment"


"""
Specifies the current mode of operation.
"""

MODES: dict[str, ModeId] = {
    "SU": ModeId.START_UP,
    "ER": ModeId.ERROR_MODE,
    "FS": ModeId.FAIL_SAFE,
    "LS": ModeId.LEAKAGE_PROTECTION,
    "MC": ModeId.MANUAL_CONTROL,
    "RS": ModeId.RINSE,
    "ST": ModeId.SELF_TEST,
    "TD": ModeId.THERMAL_DISINFECTION,
    "UD": ModeId.UPDATE,
    "WO": ModeId.WATER_OFF,
    "WT": ModeId.WATER_TREATMENT,
}
"""
Mode short codes to readable strings mapping.
"""

INVERSE_MODES: dict[ModeId, str] = {v: k for k, v in MODES.items()}
"""
Mode readable strings to short code mapping.
"""


def validate_mode_id(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, str) and v in MODES:
        return MODES[v]
    return v


def serialize_mode_id(v: ModeId | None) -> str | None:
    if v is None:
        return None
    if v == ModeId.UNKNOWN:
        return "unknown"
    return INVERSE_MODES.get(v)


class ModeResponse(BaseModel):
    """
    Represents the current mode of operation.

    Attributes
    ----------
    id : ModeId | None
        Mode identifier.
    name : str | None
        Mode display name.
    """

    model_config = ConfigDict(
        serialize_by_alias=True, validate_by_name=True, validate_by_alias=True
    )

    id: Annotated[
        ModeId | None,
        Field(alias="id"),
        BeforeValidator(validate_mode_id),
        PlainSerializer(serialize_mode_id),
    ] = None

    name: Annotated[str | None, Field(alias="name")] = None

    raw_id: str | None = Field(default=None, exclude=True, repr=False)

    @model_validator(mode="before")
    @classmethod
    def _preserve_unknown(cls, data: object) -> object:
        """Keep new wire codes without inventing a known device state."""
        if not isinstance(data, dict):
            return data
        value = data.get("id")
        if (
            isinstance(value, str)
            and value not in MODES
            and value not in ModeId.__members__.values()
        ):
            data = dict(data)
            data["raw_id"] = value
            data["id"] = ModeId.UNKNOWN
        return data
