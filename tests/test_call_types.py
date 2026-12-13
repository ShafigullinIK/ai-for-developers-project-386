from datetime import UTC, datetime

import pytest
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright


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
