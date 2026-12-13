from django.conf import settings
from django.db import OperationalError, connection
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from .availability import available_days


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
                {
                    "id": call_type_id,
                    "name": call_type["name"],
                    "durationMinutes": call_type["duration_minutes"],
                }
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
