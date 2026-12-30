from ._validation import consumption, parse_body, pause_minutes, validate
from .auth import Auth
from .client import Client, Formats, Locales
from .models import (
    DeviceResponse,
    MeasurementResponse,
    StateResponse,
    StatisticsResponse,
)


class ApiClient(Client):
    """
    Synchronous Biocat REST API v1 client.
    """

    def __init__(self, auth: Auth) -> None:
        self.auth = auth

    def acknowledge_event(self) -> None:
        self.auth.get("v1/ackevent")

    def enable_absence(self) -> None:
        self.auth.get("v1/absence/enable")

    def disable_absence(self) -> None:
        self.auth.get("v1/absence/disable")

    def pause_leakage_protection(self, minutes: int) -> None:
        self.auth.get(
            path="v1/leakageprotection/pause",
            params={"minutes": pause_minutes(minutes)},
        )

    def unpause_leakage_protection(self) -> None:
        self.auth.get("v1/leakageprotection/unpause")

    def start_self_test(self) -> None:
        self.auth.get("v1/selftest")

    def get_measurements(self) -> MeasurementResponse:
        response = self.auth.get("v1/measurements/direct")
        return validate(MeasurementResponse, parse_body(response.content))

    def start_micro_leakage_measurement(self) -> None:
        self.auth.get("v1/mlmeasurement/start")

    def get_daily_statistics(self) -> StatisticsResponse:
        response = self.auth.get("v1/statistics/daily/direct")
        return validate(StatisticsResponse, parse_body(response.content))

    def get_todays_consumption(self) -> float:
        response = self.auth.get("v1/statistics/cumulative/daily")
        return consumption(response.content)

    def get_total_consumption(self) -> float:
        response = self.auth.get("v1/statistics/cumulative/total")
        return consumption(response.content)

    def open_water_supply(self) -> None:
        self.auth.get("v1/watersupply/open")

    def close_water_supply(self) -> None:
        self.auth.get("v1/watersupply/close")

    def get_state(
        self, locale: Locales = "de", format: Formats = "plain"
    ) -> StateResponse:
        response = self.auth.get(
            path="v1/state", params={"locale": locale, "format": format}
        )
        return validate(StateResponse, parse_body(response.content))

    def get_device_info(self) -> DeviceResponse:
        response = self.auth.get("v1/device")
        return validate(DeviceResponse, parse_body(response.content))
