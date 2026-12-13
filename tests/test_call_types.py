from datetime import UTC, datetime, timedelta

import pytest
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

from call_calendar.models import Booking

DESIGN_REVIEW = {
    "id": "design-review",
    "name": "Разбор дизайна",
    "description": "Обсудим макет",
    "durationMinutes": 25,
}


def post_call_type(client, **fields):
    return client.post(
        "/api/call-types",
        {**DESIGN_REVIEW, **fields},
        content_type="application/json",
    )


@pytest.mark.django_db
def test_guest_catalog_returns_descriptions_in_order(client):
    response = client.get("/api/call-types")

    assert response.status_code == 200
    assert response.json() == {
        "timeZone": "Asia/Almaty",
        "callTypes": [
            {
                "id": "short",
                "name": "Короткий звонок",
                "description": "Короткое обсуждение одного вопроса.",
                "durationMinutes": 30,
            },
            {
                "id": "hour",
                "name": "Часовой звонок",
                "description": "Подробное обсуждение нескольких вопросов.",
                "durationMinutes": 60,
            },
        ],
    }


def test_guest_can_compare_and_choose_each_call_type(live_server, monkeypatch):
    monkeypatch.setattr(
        timezone, "now", lambda: datetime(2026, 6, 1, 4, 15, tzinfo=UTC)
    )

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.goto(live_server.url)
        call_types = page.get_by_role("list", name="Доступные типы звонков")
        entries = call_types.get_by_role("listitem")
        expected = [
            "Короткий звонок · 30 мин Короткое обсуждение одного вопроса.",
            "Часовой звонок · 60 мин Подробное обсуждение нескольких вопросов.",
        ]

        expect(entries).to_have_text(expected, use_inner_text=True)
        page.reload()
        expect(entries).to_have_text(expected, use_inner_text=True)

        call_type = page.get_by_label("Тип звонка", exact=True)
        date = page.get_by_label("Дата", exact=True)
        start_time = page.get_by_label("Время начала", exact=True)
        for call_type_id, start in (
            ("short", "2026-06-01T12:30:00Z"),
            ("hour", "2026-06-01T12:00:00Z"),
        ):
            call_type.select_option(call_type_id)
            date.select_option("2026-06-01")
            start_time.select_option(start)
            expect(start_time).to_have_value(start)

        browser.close()


@pytest.mark.django_db
def test_owner_created_type_is_appended_to_the_guest_catalog(client):
    original = client.get("/api/call-types").json()
    response = post_call_type(
        client, name="  Разбор дизайна  ", description="  Обсудим макет  "
    )

    assert response.status_code == 201
    assert response.json() == DESIGN_REVIEW
    catalog = client.get("/api/call-types")
    assert catalog.status_code == 200
    assert catalog.json() == {
        "timeZone": "Asia/Almaty",
        "callTypes": [*original["callTypes"], DESIGN_REVIEW],
    }


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", ""),
        ("id", "Design-review"),
        ("id", "-design"),
        ("id", "design--review"),
        ("id", "design-"),
        ("id", "a" * 65),
        ("name", "   "),
        ("name", "я" * 151),
        ("description", "   "),
        ("description", "я" * 1001),
        ("durationMinutes", 0),
        ("durationMinutes", 25.5),
        ("durationMinutes", "25"),
        ("durationMinutes", True),
        ("durationMinutes", 541),
    ],
)
def test_invalid_call_type_field_leaves_catalog_unchanged(client, field, value):
    original = client.get("/api/call-types").json()

    response = post_call_type(client, **{field: value})

    assert response.status_code == 400
    assert set(response.json()["errors"]) == {field}
    assert client.get("/api/call-types").json() == original


@pytest.mark.django_db
@pytest.mark.parametrize("identifier", ["short", "hour", "design-review"])
def test_occupied_call_type_id_does_not_overwrite_the_catalog(client, identifier):
    if identifier == "design-review":
        assert post_call_type(client).status_code == 201
    original = client.get("/api/call-types").json()

    response = post_call_type(client, id=identifier, name="Другое название")

    assert response.status_code == 409
    assert response.json()["errors"] == {"id": "Этот идентификатор уже занят"}
    assert client.get("/api/call-types").json() == original


@pytest.mark.django_db
def test_guest_can_book_a_created_type_on_the_shared_calendar(client, monkeypatch):
    monkeypatch.setattr(
        timezone, "now", lambda: datetime(2026, 6, 1, 4, 15, tzinfo=UTC)
    )
    assert post_call_type(client).status_code == 201
    guest = {"name": "Анна", "email": "anna@example.com"}
    previous = client.post(
        "/api/bookings",
        {**guest, "callTypeId": "hour", "startsAt": "2026-06-02T04:40:00Z"},
        content_type="application/json",
    )
    assert previous.status_code == 201

    availability = client.get("/api/availability", {"callTypeId": "design-review"})
    assert availability.status_code == 200
    day = next(
        day for day in availability.json()["days"] if day["date"] == "2026-06-02"
    )
    assert day["startTimes"][:2] == ["2026-06-02T04:00:00Z", "2026-06-02T04:10:00Z"]
    assert "2026-06-02T04:20:00Z" not in day["startTimes"]
    assert "2026-06-02T05:40:00Z" in day["startTimes"]

    booked = client.post(
        "/api/bookings",
        {**guest, "callTypeId": "design-review", "startsAt": day["startTimes"][0]},
        content_type="application/json",
    )
    assert booked.status_code == 201
    assert booked.json() == {
        "callType": {
            "id": "design-review",
            "name": "Разбор дизайна",
            "durationMinutes": 25,
        },
        "startsAt": "2026-06-02T04:00:00Z",
        "endsAt": "2026-06-02T04:25:00Z",
        "timeZone": "Asia/Almaty",
    }

    overlap = client.post(
        "/api/bookings",
        {**guest, "callTypeId": "short", "startsAt": "2026-06-02T04:10:00Z"},
        content_type="application/json",
    )
    assert overlap.status_code == 409

    upcoming = client.get("/api/bookings/upcoming")
    assert upcoming.status_code == 200
    assert upcoming.json()["bookings"][0] == {
        "startsAt": "2026-06-02T04:00:00Z",
        "endsAt": "2026-06-02T04:25:00Z",
        "callType": {"id": "design-review", "name": "Разбор дизайна"},
        "guestName": "Анна",
        "guestEmail": "anna@example.com",
    }


@pytest.mark.django_db
def test_owner_can_use_the_full_schedule_interval_even_when_all_dates_are_booked(
    client, monkeypatch
):
    monday_open = datetime(2026, 6, 1, 4, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: monday_open - timedelta(hours=1))
    Booking.objects.bulk_create(
        [
            Booking(
                call_type_id="short",
                starts_at=monday_open + timedelta(days=offset),
                ends_at=monday_open + timedelta(days=offset, hours=9),
            )
            for offset in (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)
        ]
    )
    assert client.get("/api/availability", {"callTypeId": "short"}).json() == {
        "days": []
    }

    longest = post_call_type(client, durationMinutes=540)
    assert longest.status_code == 201
    assert longest.json() == {**DESIGN_REVIEW, "durationMinutes": 540}
    shortest = post_call_type(client, id="a" * 64, durationMinutes=1)
    assert shortest.status_code == 201
    assert shortest.json() == {**DESIGN_REVIEW, "id": "a" * 64, "durationMinutes": 1}

    catalog = client.get("/api/call-types").json()
    too_long = post_call_type(client, id="too-long", durationMinutes=541)
    assert too_long.status_code == 400
    assert too_long.json()["errors"] == {
        "durationMinutes": "Звонок такой длительности не помещается в график."
    }
    assert catalog["callTypes"][-2:] == [longest.json(), shortest.json()]
    assert client.get("/api/call-types").json() == catalog


def test_owner_can_correct_call_type_errors_and_save_without_signing_in(live_server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        response = page.goto(f"{live_server.url}/owner/call-types/new/")
        assert response.status == 200

        identifier = page.get_by_label("Идентификатор", exact=True)
        name = page.get_by_label("Название", exact=True)
        description = page.get_by_label("Описание", exact=True)
        duration = page.get_by_label("Длительность в минутах", exact=True)
        submit = page.get_by_role("button", name="Создать тип звонка")

        identifier.fill("short")
        name.fill(DESIGN_REVIEW["name"])
        description.fill(DESIGN_REVIEW["description"])
        duration.fill("541")
        submit.click()

        expect(duration).to_have_accessible_description(
            "Звонок такой длительности не помещается в график."
        )
        expect(identifier).to_have_value("short")
        expect(name).to_have_value(DESIGN_REVIEW["name"])
        expect(description).to_have_value(DESIGN_REVIEW["description"])
        expect(duration).to_have_value("541")

        duration.fill("25")
        submit.click()
        expect(identifier).to_have_accessible_description(
            "Этот идентификатор уже занят"
        )
        expect(identifier).to_have_value("short")
        expect(name).to_have_value(DESIGN_REVIEW["name"])
        expect(description).to_have_value(DESIGN_REVIEW["description"])
        expect(duration).to_have_value("25")

        identifier.fill(DESIGN_REVIEW["id"])
        with page.expect_response(f"{live_server.url}/api/call-types") as created:
            submit.click()

        assert created.value.status == 201
        assert created.value.request.post_data_json == DESIGN_REVIEW
        expect(page.get_by_role("heading", name="Тип звонка создан")).to_be_visible()
        expect(
            page.get_by_role("link", name="Открыть страницу записи")
        ).to_have_attribute("href", "/")
        browser.close()
