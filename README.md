# BIOCAT Python Client Library

[![Test Python Package][releases-shield]][releases]
[![PyPI version][pypi-shield]][pypi]
[![PyPI License][license-shield]][license]


## About

A Python client library to connect to BIOCAT devices.


## Installation

```bash
pip install pyocat
```

## Usage

```python
import asyncio
import httpx2

from pyocat import AsyncAuth, AsyncApiClient

async def main():
    async with httpx2.AsyncClient(timeout=10) as client:
        auth = AsyncAuth(client, "<api-key>", timeout=10)
        api = AsyncApiClient(auth)
        state = await api.get_state()
        print(state)

if __name__ == "__main__":
    asyncio.run(main())
```

## Changes in 1.10.0

This release targets Python 3.12+ with HTTPX2.
The original sync and async endpoint names are preserved. The unused console
entry point referring to a missing module was removed. No device action is
retried by this library. Use a transport without retries for device commands.

- `SU` maps to `ModeId.START_UP`. Unknown codes map to the corresponding
  `UNKNOWN` enum. Inspect `mode.raw_id`, `state.raw_ml_state`, or
  `event.raw_category` for the received value. Normalized dumps omit these
  fields. Never interpret an unknown mode as an open or closed valve.
- UTC fields accept ISO datetimes with or without offsets. Naive timestamps
  on these fields are UTC. Explicit offsets are converted to UTC.
- Both tap field spellings are accepted. The canonical `lastWaterTapVolume`
  and `lastWaterTapDuration` take precedence and are emitted on serialization.
  Integer and fractional measurements are accepted, including water temperature.
  The supplied v1 schema specifies integer temperature, so decimal support
  is a compatibility extension.
- Duplicate JSON keys and non-finite numbers invalidate the entire response.
- Online flags and sensor capability flags require booleans. Consumption and
  physical volumes must be finite and nonnegative. Read endpoints require
  identity, online state, recognized measurement fields or valid statistics
  as appropriate. Partial nested events remain supported.
- `Auth` and `AsyncAuth` accept keyword-only `timeout` (20 seconds) and
  `max_response_bytes` (524288). Shorter client phase timeouts are respected.
  Async calls enforce a total deadline. Sync calls check elapsed time between
  reads and on completion, so blocking I/O can extend the elapsed time.
  Redirects and compressed responses are rejected. The client requests identity
  encoding. The caller owns the session and must use a trusted HTTPS endpoint.
- Task cancellation propagates as `asyncio.CancelledError`. The old exception
  name remains importable. HTTP 400 raises `WTCApiBadRequestError`, a subclass
  of `WTCApiRequestError`. Use `exc.status_code` and `exc.retry_after` directly.
  HTTP 429 accepts seconds and HTTP dates. Missing or invalid delay yields
  `None`. Do not use the exception chain to extract headers.

## Development

Set-up poetry and venv:

```bash
sudo apt update
sudo apt install pipx -y
pipx ensurepath
pipx install poetry
source ~/.bashrc
poetry install
```

Execute to download dependencies:

```bash
poetry install
```

Execute to run the unit tests:

```bash
poetry run pytest -vv
```

Execute to build the library:

```bash
poetry build
```

## Release

Update version string in `pyproject.toml`.
On GitHub navigate to Releases and create a new tag and release with the same version.
The CI/CD pipeline automatically builds and releases the new version on PyPI.

## License

MIT License

Copyright (c) 2026 WATERCryst GmbH

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

[releases-shield]: https://github.com/WATERCryst/pyocat/actions/workflows/push.pipeline.yml/badge.svg?branch=main
[releases]: https://github.com/WATERCryst/pyocat/actions/workflows/push.pipeline.yml
[pypi-shield]: https://img.shields.io/pypi/v/pyocat
[pypi]: https://pypi.org/project/pyocat
[license-shield]: https://img.shields.io/pypi/l/pyocat
[license]: https://raw.githubusercontent.com/WATERCryst/pyocat/refs/heads/main/LICENSE
