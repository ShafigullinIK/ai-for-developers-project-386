from django.conf import settings
from django.contrib import admin

from .catalog import find_call_type
from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "call_type_name",
        "starts_at",
        "ends_at",
        "guest_name",
        "guest_email",
    )
    ordering = ("-starts_at",)
    date_hierarchy = "starts_at"
    search_fields = ("guest_email__iexact",)
    search_help_text = "Введите email гостя целиком."
    readonly_fields = ("call_type_name",)
    fields = (
        "call_type_name",
        "call_type_id",
        "starts_at",
        "ends_at",
        "guest_name",
        "guest_email",
    )

    @admin.display(description="Тип звонка")
    def call_type_name(self, booking):
        if booking is None:
            return None
        call_type = find_call_type(booking.call_type_id)
        return call_type["name"] if call_type else booking.call_type_id

    def changelist_view(self, request, extra_context=None):
        context = {
            "subtitle": f"Часовой пояс календаря — {settings.CALENDAR_TIME_ZONE}",
            **(extra_context or {}),
        }
        return super().changelist_view(request, extra_context=context)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        context = {
            "subtitle": f"Часовой пояс календаря — {settings.CALENDAR_TIME_ZONE}",
            **(extra_context or {}),
        }
        return super().change_view(request, object_id, form_url, context)
