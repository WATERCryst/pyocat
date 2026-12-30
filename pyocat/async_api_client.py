from ._validation import consumption, parse_body, pause_minutes, validate
from .async_auth import AsyncAuth
from .async_client import AsyncClient, Formats, Locales
from .models import (
    DeviceResponse,
    MeasurementResponse,
    StateResponse,
    StatisticsResponse,
)


class AsyncApiClient(AsyncClient):
    """
    Asynchronous Biocat REST API v1 client.
    """

    def __init__(self, auth: AsyncAuth) -> None:
        self.auth = auth

    async def acknowledge_event(self) -> None:
        await self.auth.get("v1/ackevent")

    async def enable_absence(self) -> None:
        await self.auth.get("v1/absence/enable")

    async def disable_absence(self) -> None:
        await self.auth.get("v1/absence/disable")

    async def pause_leakage_protection(self, minutes: int) -> None:
        await self.auth.get(
            path="v1/leakageprotection/pause",
            params={"minutes": pause_minutes(minutes)},
        )

    async def unpause_leakage_protection(self) -> None:
        await self.auth.get("v1/leakageprotection/unpause")

    async def start_self_test(self) -> None:
        await self.auth.get("v1/selftest")

    async def get_measurements(self) -> MeasurementResponse:
        response = await self.auth.get("v1/measurements/direct")
        return validate(MeasurementResponse, parse_body(response.content))

    async def start_micro_leakage_measurement(self) -> None:
        await self.auth.get("v1/mlmeasurement/start")

    async def get_daily_statistics(self) -> StatisticsResponse:
        response = await self.auth.get("v1/statistics/daily/direct")
        return validate(StatisticsResponse, parse_body(response.content))

    async def get_todays_consumption(self) -> float:
        response = await self.auth.get("v1/statistics/cumulative/daily")
        return consumption(response.content)

    async def get_total_consumption(self) -> float:
        response = await self.auth.get("v1/statistics/cumulative/total")
        return consumption(response.content)

    async def open_water_supply(self) -> None:
        await self.auth.get("v1/watersupply/open")

    async def close_water_supply(self) -> None:
        await self.auth.get("v1/watersupply/close")

    async def get_state(
        self, locale: Locales = "de", format: Formats = "plain"
    ) -> StateResponse:
        response = await self.auth.get(
            path="v1/state", params={"locale": locale, "format": format}
        )
        return validate(StateResponse, parse_body(response.content))

    async def get_device_info(self) -> DeviceResponse:
        response = await self.auth.get("v1/device")
        return validate(DeviceResponse, parse_body(response.content))
