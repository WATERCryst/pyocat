"""Exercise the same HTTPX2 transport the distributed client uses."""

import httpx2
import pytest


class MockEndpoint:
    def __init__(self):
        self.expected = None
        self.calls = 0

    def add_response(self, *, url, **kwargs):
        self.expected = url
        self.kwargs = kwargs

    def __call__(self, request):
        self.calls += 1
        assert request.method == "GET"
        assert str(request.url) == self.expected
        return httpx2.Response(200, **self.kwargs)


@pytest.fixture
def httpx_mock():
    endpoint = MockEndpoint()
    yield endpoint
    assert endpoint.calls == 1
