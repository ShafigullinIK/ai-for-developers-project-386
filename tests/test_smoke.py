import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse


def test_booking_page_opens_for_hexlet_host(client):
    page = client.get("/", HTTP_HOST="calendar.test:8080")

    assert page.status_code == 200
    assert b"/static/frontend/app.js" in page.content


@pytest.mark.django_db
def test_scaffold_serves_the_page_and_reports_postgres_health(client):
    page = client.get(reverse("home"))

    assert page.status_code == 200
    assert b"/static/frontend/app.js" in page.content
    assert finders.find("frontend/app.js")

    health = client.get(reverse("health"))

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
