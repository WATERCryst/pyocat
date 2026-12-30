from typing import Annotated

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from ._types import NonNegative, Number


class MeasurementResponse(BaseModel):
    """
    Represents current measurement data.

    Attributes
    ----------
    water_temp : Number | None
        Water temperature in degree celsius [°C].
    pressure : NonNegative | None
        Pressure in [bar].
    flow_rate : NonNegative | None
        Flow rate in liters per minute [L/min].
    todays_consumption : NonNegative | None
        The total water consumption for the current day in liters [L].
    total_consumption : NonNegative | None
        The total water consumption in liters [L].
    last_water_tap_volume : NonNegative | None
        Volume of the last water tapping in liters [L].
    last_water_tap_duration : NonNegative | None
        Duration of the last water tapping in seconds [sec].
    """

    model_config = ConfigDict(
        serialize_by_alias=True, validate_by_name=True, validate_by_alias=True
    )

    water_temp: Annotated[Number | None, Field(alias="waterTemp")] = None

    pressure: Annotated[NonNegative | None, Field(alias="pressure")] = None

    flow_rate: Annotated[NonNegative | None, Field(alias="flowRate")] = None

    todays_consumption: Annotated[
        NonNegative | None, Field(alias="todaysConsumption")
    ] = None

    total_consumption: Annotated[
        NonNegative | None, Field(alias="totalConsumption")
    ] = None

    last_water_tap_volume: Annotated[
        NonNegative | None,
        Field(
            alias="lastWaterTapVolume",
            validation_alias=AliasChoices("lastWaterTapVolume", "waterTapVolume"),
        ),
    ] = None

    last_water_tap_duration: Annotated[
        NonNegative | None,
        Field(
            alias="lastWaterTapDuration",
            validation_alias=AliasChoices("lastWaterTapDuration", "waterTapDuration"),
        ),
    ] = None
