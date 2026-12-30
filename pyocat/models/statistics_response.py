from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from ._types import NonNegative, UtcDateTime


class StatisticsResponseEntry(BaseModel):
    """
    A consumption statistics data point.

    Attributes
    ----------
    consumption : NonNegative | None
        Water consumption for this day in liters [L].
    date : UtcDateTime | None
        UTC date of the measurement.
    """

    model_config = ConfigDict(
        serialize_by_alias=True, validate_by_name=True, validate_by_alias=True
    )

    consumption: Annotated[NonNegative | None, Field(alias="consumption")] = None

    date: Annotated[UtcDateTime | None, Field(alias="date")] = None


class StatisticsResponse(BaseModel):
    """
    Represents a list of consumption statistics data points.

    Attributes
    ----------
    entries : list[StatisticsResponseEntry]
        List of data points.
    """

    model_config = ConfigDict(
        serialize_by_alias=True, validate_by_name=True, validate_by_alias=True
    )

    entries: Annotated[
        list[StatisticsResponseEntry], Field(alias="entries", default_factory=list)
    ]
