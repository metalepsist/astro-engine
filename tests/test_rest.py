"""REST fields that the engine reads but the golden cases do not send."""

from __future__ import annotations

from typing import Any

import pytest

NYC = {"year": 1990, "month": 6, "day": 15, "hour": 14, "minute": 30, "lat": 40.7, "lng": -74.0,
       "time_known": True}  # fmt: skip


@pytest.fixture(scope="module")
def client(rest_app: Any) -> Any:
    from fastapi.testclient import TestClient

    return TestClient(rest_app)


def test_horary_receives_the_question(client: Any) -> None:
    body = {**NYC, "tz": "Asia/Seoul", "question": "When?", "question_time": "2026-06-07 12:30"}
    horary = client.post("/horary", json=body).json()["horary"]
    assert horary["question_utc"] == "2026-06-07 03:30:00"
    assert horary["question_text"] == "When?"


def test_generic_endpoint_takes_a_partner(client: Any) -> None:
    response = client.post("/chart", json={**NYC, "mode": "compatibility", "partner": NYC})
    assert response.status_code == 200
    assert "overall_score" in response.json()["compatibility"]


def test_event_labels(client: Any) -> None:
    body = {**NYC, "mode": "event", "subject": "Launch", "kind": "company", "place": "Seoul"}
    event = client.post("/chart", json=body).json()["event_chart"]
    assert event["subject"] == "Launch"
    assert event["_meta"]["kind"] == "company"
    assert event["moment"]["place"] == "Seoul"


def test_utc_offset_replaces_the_default_zone_only(client: Any) -> None:
    info = client.post("/moon-phase", json={**NYC, "utc_offset": -4}).json()["_meta"]
    assert info["birth_utc"] == "1990-06-15 18:30"
    info = client.post("/moon-phase", json={**NYC, "utc_offset": -4, "tz": "Asia/Seoul"}).json()["_meta"]
    assert info["birth_utc"] == "1990-06-15 05:30"


def test_question_fields_reach_openapi(client: Any) -> None:
    fields = client.get("/openapi.json").json()["components"]["schemas"]["BirthData"]["properties"]
    assert {"question", "question_time", "utc_offset", "subject"} <= set(fields)


def test_api_key(client: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sky_machine.server.rest.EXPECTED_API_KEY", "sk_test")
    for header, status in (("sk_test", 200), ("Bearer sk_test", 200), ("Bearer sk_tesT", 403), (None, 403)):
        headers = {"Authorization": header} if header else {}
        assert client.post("/moon-phase", json=NYC, headers=headers).status_code == status
