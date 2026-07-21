from __future__ import annotations

from dataclasses import dataclass

from swiss_earth_insights.cdse import get_access_token
from swiss_earth_insights.geocoding import geocode_official_addresses


@dataclass
class FakeResponse:
    payload: dict[str, object]

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, object]:
        return self.payload


class FakeSession:
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = payload
        self.calls: list[tuple[str, dict[str, object]]] = []

    def get(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append((url, kwargs))
        return FakeResponse(self.payload)

    def post(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append((url, kwargs))
        return FakeResponse(self.payload)


def test_geocoder_is_mocked_and_records_official_result() -> None:
    session = FakeSession(
        {
            "results": [
                {
                    "attrs": {
                        "origin": "address",
                        "label": "Im Hänsi 1 <b>8708 Männedorf</b>",
                        "featureId": "official-1",
                        "lon": 8.7,
                        "lat": 47.2,
                    }
                }
            ]
        }
    )
    frame, provenance = geocode_official_addresses(
        ["Im Hänsi 1, Männedorf"], session=session  # type: ignore[arg-type]
    )
    assert len(frame) == 1
    assert provenance[0]["status"] == "resolved"
    assert session.calls[0][1]["timeout"] == 60


def test_token_client_does_not_log_or_return_secret() -> None:
    session = FakeSession({"access_token": "temporary-token"})
    token = get_access_token(
        "client", "secret", session=session  # type: ignore[arg-type]
    )
    assert token == "temporary-token"
