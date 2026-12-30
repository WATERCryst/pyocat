"""Public behavior at the transport and model boundaries."""

import asyncio
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx2 as http
import pytest
from pydantic import ValidationError

import pyocat as lib
from pyocat.models import (
    EventCategory,
    EventResponse,
    MeasurementResponse,
    MessageResponse,
    MlState,
    ModeId,
    StateResponse,
    StatisticsResponse,
)


def test_forward_compatibility():
    raw = {
        "online": True,
        "mode": {"id": "ZX"},
        "event": {"category": "new"},
        "mlState": "v2-test",
    }
    state = StateResponse.model_validate(raw)
    assert state.online
    assert (state.mode.id, state.mode.raw_id) == (ModeId.UNKNOWN, "ZX")
    assert (state.ml_state, state.raw_ml_state) == (MlState.UNKNOWN, "v2-test")
    assert (state.event.category, state.event.raw_category) == (
        EventCategory.UNKNOWN,
        "new",
    )
    assert state.model_dump(mode="json")["mode"]["id"] == "unknown"
    assert state.model_dump(mode="json")["mlState"] == "unknown"
    assert raw["mode"]["id"] == "ZX"


def test_start_up():
    state = StateResponse.model_validate({"online": True, "mode": {"id": "SU"}})
    assert state.mode.id is ModeId.START_UP
    assert state.model_dump()["mode"]["id"] == "SU"


@pytest.mark.parametrize(
    "stamp",
    ["2026-01-01T10:00:00", "2026-01-01T10:00:00Z", "2026-01-01T11:00:00+01:00"],
)
def test_all_utc_fields(stamp):
    target = datetime(2026, 1, 1, 10, tzinfo=UTC)
    assert EventResponse(timestamp=stamp).timestamp == target
    key = "pauseLeakageProtectionUntilUTC"
    assert (
        MessageResponse.model_validate({key: stamp}).pause_leakage_protection_until_utc
        == target
    )
    assert (
        StateResponse.model_validate(
            {"waterProtection": {key: stamp}}
        ).water_protection.pause_leakage_protection_until_utc
        == target
    )
    assert (
        StatisticsResponse.model_validate({"entries": [{"date": stamp}]})
        .entries[0]
        .date
        == target
    )


@pytest.mark.parametrize(
    "stamp",
    ["2026-01-01", "2026-01-01X10:00", 123, True, 12.5],
)
def test_bad_utc_fields(stamp):
    with pytest.raises(ValidationError):
        EventResponse(timestamp=stamp)


def test_aliases():
    m = MeasurementResponse.model_validate(
        {"waterTemp": 23.7, "waterTapDuration": 3.5, "waterTapVolume": 5.3}
    )
    assert (m.water_temp, m.last_water_tap_duration, m.last_water_tap_volume) == (
        23.7,
        3.5,
        5.3,
    )
    assert m.model_dump()["lastWaterTapVolume"] == 5.3
    assert "waterTapVolume" not in m.model_dump()
    assert (
        MeasurementResponse.model_validate(
            {"lastWaterTapVolume": 0, "waterTapVolume": 5}
        ).last_water_tap_volume
        == 0
    )


@pytest.mark.parametrize(
    ("method", "body"),
    [
        ("get_measurements", b'{"flowRate":-1}'),
        ("get_measurements", b"{}"),
        ("get_measurements", b'{"pressure":Infinity}'),
        ("get_measurements", b'{"flowRate":"1"}'),
        ("get_device_info", b'{"biocatSerial":" "}'),
        ("get_device_info", b'{"biocatSerial":"a","hasPressureSensor":1}'),
        ("get_state", b'{"online":"false"}'),
        ("get_state", b"{}"),
        ("get_state", b"null"),
        ("get_daily_statistics", b'{"entries":[{}]}'),
        (
            "get_daily_statistics",
            b'{"entries":[{"date":"2026-12-01T12:00:00Z","consumption":true}]}',
        ),
        ("get_todays_consumption", b"true"),
        ("get_todays_consumption", b"NaN"),
        ("get_total_consumption", b"-1"),
        ("get_total_consumption", b'"5"'),
        ("get_total_consumption", b"1e400"),
        ("get_state", b"BAD-SECRET"),
    ],
)
def test_bad_api(method, body):
    with http.Client(
        transport=http.MockTransport(lambda req: http.Response(200, content=body))
    ) as client:
        with pytest.raises(lib.WTCApiValidationError) as err:
            getattr(lib.ApiClient(lib.Auth(client, "SECRET")), method)()
        assert "SECRET" not in str(err.value)
        assert err.value.__suppress_context__


@pytest.mark.parametrize(
    ("code", "error"),
    [
        (302, lib.WTCApiRequestError),
        (204, lib.WTCApiRequestError),
        (400, lib.WTCApiBadRequestError),
        (401, lib.WTCApiUnauthorizedError),
        (403, lib.WTCApiDisabledError),
        (429, lib.WTCApiQuotaExceededError),
        (500, lib.WTCApiServerError),
    ],
)
@pytest.mark.asyncio
async def test_status_both_clients(code, error):
    urls = []

    def handler(req):
        urls.append(str(req.url))
        assert req.headers["x-api-key"] == "SECRET"
        return http.Response(
            code,
            headers={"Location": "https://invalid.invalid", "Retry-After": "120"},
            content=b"SECRET",
        )

    with http.Client(
        transport=http.MockTransport(handler), follow_redirects=True
    ) as client:
        with pytest.raises(error) as sync:
            lib.ApiClient(lib.Auth(client, "SECRET")).close_water_supply()
    async with http.AsyncClient(
        transport=http.MockTransport(handler), follow_redirects=True
    ) as ac:
        with pytest.raises(error) as asynchronous:
            await lib.AsyncApiClient(lib.AsyncAuth(ac, "SECRET")).close_water_supply()
    assert urls == ["https://appapi.watercryst.com/v1/watersupply/close"] * 2
    for exc in (sync.value, asynchronous.value):
        assert exc.status_code == code
        assert exc.retry_after == (120 if code == 429 else None)
        assert "SECRET" not in repr(exc)
        assert exc.__cause__ is None


@pytest.mark.parametrize("header", ["future", "wrong", "-20", "nan", "inf", "0", None])
def test_retry(header):
    value = (
        format_datetime(datetime.now(UTC) + timedelta(seconds=30), usegmt=True)
        if header == "future"
        else header
    )
    with http.Client(
        transport=http.MockTransport(
            lambda r: http.Response(
                429, headers={"Retry-After": value} if value else {}
            )
        )
    ) as client:
        with pytest.raises(lib.WTCApiQuotaExceededError) as err:
            lib.Auth(client, "key").get("test")
    if header == "future":
        assert 27 <= err.value.retry_after <= 30
    elif header == "0":
        assert err.value.retry_after == 0
    else:
        assert err.value.retry_after is None


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel", [True, False])
async def test_async_deadline_and_cancellation(cancel):
    entered = asyncio.Event()
    calls = []

    async def wait(req):
        calls.append(req)
        entered.set()
        await asyncio.Event().wait()

    async with http.AsyncClient(transport=http.MockTransport(wait)) as client:
        api = lib.AsyncApiClient(
            lib.AsyncAuth(client, "k", timeout=10 if cancel else 0.05)
        )
        task = asyncio.create_task(api.open_water_supply())
        await asyncio.wait_for(entered.wait(), 1)
        if cancel:
            task.cancel()
        with pytest.raises(
            asyncio.CancelledError if cancel else lib.WTCApiTimeoutError
        ):
            await task
    assert len(calls) == 1


@pytest.mark.parametrize("minutes", [True, 0, 4321, 1.5])
def test_invalid_pause(minutes):
    with http.Client(
        transport=http.MockTransport(lambda req: pytest.fail("Unexpected call"))
    ) as client:
        with pytest.raises(lib.WTCApiValidationError):
            lib.ApiClient(lib.Auth(client, "k")).pause_leakage_protection(minutes)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("exception", "expected"),
    [
        (http.ReadTimeout, lib.WTCApiTimeoutError),
        (http.ConnectError, lib.WTCApiRequestError),
    ],
)
async def test_network_errors(exception, expected):
    def fail(req):
        raise exception("SECRET")

    with http.Client(transport=http.MockTransport(fail)) as client:
        with pytest.raises(expected) as info:
            lib.Auth(client, "k").get("test")
        assert "SECRET" not in str(info.value)
    async with http.AsyncClient(transport=http.MockTransport(fail)) as ac:
        with pytest.raises(expected):
            await lib.AsyncAuth(ac, "k").get("test")


class Chunks(http.SyncByteStream, http.AsyncByteStream):
    def __init__(self):
        self.closed = False

    def __iter__(self):
        yield b"123"
        yield b"456"

    async def __aiter__(self):
        for chunk in self:
            yield chunk

    def close(self):
        self.closed = True

    async def aclose(self):
        self.closed = True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Content-Length": "10"},
        {"Content-Length": "-1"},
        {"Content-Length": "invalid"},
        {"Content-Encoding": "gzip"},
    ],
)
async def test_size_limits(headers):
    streams = []

    def handler(request):
        streams.append(Chunks())
        return http.Response(200, headers=headers, stream=streams[-1])

    with http.Client(transport=http.MockTransport(handler)) as client:
        with pytest.raises(lib.WTCApiValidationError):
            lib.Auth(client, "k", max_response_bytes=5).get("test")
    async with http.AsyncClient(transport=http.MockTransport(handler)) as ac:
        with pytest.raises(lib.WTCApiValidationError):
            await lib.AsyncAuth(ac, "k", max_response_bytes=5).get("test")
    assert all(stream.closed for stream in streams)


@pytest.mark.parametrize(
    "kwargs", [{"timeout": 0}, {"timeout": float("inf")}, {"max_response_bytes": -1}]
)
def test_bad_options(kwargs):
    with http.Client(transport=http.MockTransport(lambda req: pytest.fail())) as client:
        with pytest.raises(ValueError):
            lib.Auth(client, "k", **kwargs)


@pytest.mark.parametrize("body", [b"body", b""])
def test_sync_deadline(monkeypatch, body):
    times = iter([10, 31])
    monkeypatch.setattr("pyocat.auth.monotonic", lambda: next(times))
    with http.Client(
        transport=http.MockTransport(lambda req: http.Response(200, content=body))
    ) as client:
        with pytest.raises(lib.WTCApiTimeoutError):
            lib.Auth(client, "k").get("test")


def test_client_timeout_and_request_budget():
    def handler(request):
        assert request.extensions["timeout"] == {
            "pool": 2,
            "read": 2,
            "write": 2,
            "connect": 1,
        }
        return http.Response(200, json={"online": False})

    with http.Client(
        timeout=http.Timeout(None, connect=1, read=7),
        transport=http.MockTransport(handler),
    ) as client:
        assert not lib.ApiClient(lib.Auth(client, "k", timeout=2)).get_state().online
        assert client.timeout.read == 7


@pytest.mark.parametrize(
    "payload", [{"online": True, "event": "bad"}, {"online": True, "mode": "bad"}]
)
def test_bad_nested_objects(payload):
    with http.Client(
        transport=http.MockTransport(lambda req: http.Response(200, json=payload))
    ) as client:
        with pytest.raises(lib.WTCApiValidationError):
            lib.ApiClient(lib.Auth(client, "k")).get_state()


def test_nullable_wire_codes():
    state = StateResponse.model_validate(
        {"online": False, "mlState": None, "mode": {"id": None}}
    )
    data = state.model_dump(mode="json")
    assert data["mode"]["id"] is None
    assert data["mlState"] is None


def test_retry_naive_http_date():
    stamp = (datetime.now(UTC) + timedelta(seconds=30)).strftime("%a %b %d %H:%M:%S %Y")
    with http.Client(
        transport=http.MockTransport(
            lambda req: http.Response(429, headers={"Retry-After": stamp})
        )
    ) as client:
        with pytest.raises(lib.WTCApiQuotaExceededError) as err:
            lib.Auth(client, "key").get("test")
    assert 27 <= err.value.retry_after <= 30


@pytest.mark.parametrize(
    "body",
    [
        b'{"online":true,"online":false}',
        b'{"online":true,"mode":{"id":"WO","id":"WT"}}',
        b'{"online":true,"extra":NaN}',
        b'{"online":true,"extra":1e999}',
    ],
)
def test_ambiguous_state_is_rejected(body):
    with http.Client(
        transport=http.MockTransport(lambda _: http.Response(200, content=body))
    ) as client:
        with pytest.raises(lib.WTCApiValidationError, match="Invalid JSON"):
            lib.ApiClient(lib.Auth(client, "test")).get_state()
