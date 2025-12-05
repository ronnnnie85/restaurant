from django.contrib import admin
from .models import Reservation, Notification


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """Админский интерфейс для модели Reservation"""

    list_display = (
        "id",
        "user",
        "table",
        "reservation_datetime",
        "guests",
        "status",
        "created_at",
    )
    list_filter = ("status", "reservation_datetime", "created_at", "table__zone")
    search_fields = (
        "user__username",
        "user__email",
        "user__phone",
        "table__number",
        "special_requests",
    )
    list_editable = ("status",)
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("user", "table")
    date_hierarchy = "reservation_datetime"

    fieldsets = (
        (
            "Основная информация",
            {"fields": ("user", "table", "reservation_datetime", "guests")},
        ),
        ("Дополнительная информация", {"fields": ("special_requests", "status")}),
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Админский интерфейс для модели Notification"""

    list_display = ("user", "title", "notification_type", "is_read", "created_at")
    list_filter = ("notification_type", "is_read", "created_at")
    search_fields = ("user__username", "title", "message")
    list_editable = ("is_read",)
    readonly_fields = ("created_at",)
    raw_id_fields = ("user", "reservation")
