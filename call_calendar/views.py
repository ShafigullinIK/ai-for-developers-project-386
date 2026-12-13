import json
from datetime import UTC, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import OperationalError, connection
from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_GET, require_POST

from .availability import available_days, is_scheduled_start


@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except OperationalError:
        return JsonResponse({"status": "unavailable"}, status=503)

    return JsonResponse({"status": "ok"})


@require_GET
def call_types(request):
    return JsonResponse(
        {
            "timeZone": settings.CALENDAR_TIME_ZONE,
            "callTypes": [
                call_type_details(call_type_id, call_type)
                for call_type_id, call_type in settings.CALL_TYPES.items()
            ],
        }
    )


@require_GET
def availability(request):
    call_type = settings.CALL_TYPES.get(request.GET.get("callTypeId"))
    if call_type is None:
        return JsonResponse({"message": "Неизвестный тип звонка."}, status=404)

    return JsonResponse(
        {"days": available_days(call_type["duration_minutes"], timezone.now())}
    )


@require_POST
def create_booking(request):
    try:
        payload = json.loads(request.body)
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        return JsonResponse(
            {"code": "invalid_request", "message": "Отправьте данные бронирования."},
            status=400,
        )

    call_type_id = text_field(payload, "callTypeId")
    call_type = settings.CALL_TYPES.get(call_type_id)
    starts_at = parse_start(text_field(payload, "startsAt"))
    name = text_field(payload, "name")
    email = text_field(payload, "email")

    errors = {}
    if call_type is None:
        errors["callTypeId"] = "Выберите тип звонка."
    if starts_at is None:
        errors["startsAt"] = "Выберите время начала звонка."
    if not name or len(name) > 150:
        errors["name"] = "Введите имя длиной до 150 символов."
    try:
        validate_email(email)
    except ValidationError:
        errors["email"] = "Введите корректный email."
    if len(email) > 254:
        errors["email"] = "Введите email длиной до 254 символов."
    if errors:
        return invalid_fields(errors)

    now = timezone.now()
    if starts_at <= now:
        return JsonResponse(
            {
                "code": "start_in_past",
                "message": "Это время уже прошло. Выберите другое.",
            },
            status=400,
        )

    duration = timedelta(minutes=call_type["duration_minutes"])
    if not is_scheduled_start(starts_at, duration, now):
        return invalid_fields({"startsAt": "Это время недоступно. Выберите другое."})

    ends_at = starts_at + duration
    with connection.cursor() as cursor:
        # PostgreSQL arbitrates concurrent inserts using the exclusion constraint.
        cursor.execute(
            """
            INSERT INTO call_calendar_booking
                (call_type_id, starts_at, ends_at, guest_name, guest_email)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT ON CONSTRAINT booking_intervals_do_not_overlap DO NOTHING
            RETURNING id
            """,
            [call_type_id, starts_at, ends_at, name, email],
        )
        if cursor.fetchone() is None:
            return JsonResponse(
                {"message": "Это время уже заняли. Выберите другое."},
                status=409,
            )

    return JsonResponse(
        {
            "callType": call_type_details(call_type_id, call_type),
            "startsAt": starts_at,
            "endsAt": ends_at,
            "timeZone": settings.CALENDAR_TIME_ZONE,
        },
        status=201,
    )


def invalid_fields(errors):
    return JsonResponse(
        {
            "code": "invalid_fields",
            "message": "Проверьте данные бронирования.",
            "errors": errors,
        },
        status=400,
    )


def call_type_details(call_type_id, call_type):
    return {
        "id": call_type_id,
        "name": call_type["name"],
        "durationMinutes": call_type["duration_minutes"],
    }


def text_field(payload, field):
    value = payload.get(field)
    if not isinstance(value, str) or "\0" in value:
        return ""
    try:
        value.encode()
    except UnicodeEncodeError:
        return ""
    return value.strip()


def parse_start(value):
    try:
        start = parse_datetime(value)
        if start is not None and timezone.is_aware(start):
            return start.astimezone(UTC)
    except OverflowError, ValueError:
        pass
    return None
