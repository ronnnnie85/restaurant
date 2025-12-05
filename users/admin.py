from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, UserProfile, ContactMessage


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Кастомный админский интерфейс для модели User"""

    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "phone",
        "role",
        "is_staff",
        "is_active",
    )
    list_filter = ("role", "is_staff", "is_active", "created_at")
    search_fields = ("username", "email", "first_name", "last_name", "phone")
    ordering = ("-created_at",)

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (
            _("Персональная информация"),
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "email",
                    "phone",
                    "birth_date",
                    "avatar",
                    "preferences",
                )
            },
        ),
        (
            _("Роли и разрешения"),
            {
                "fields": (
                    "role",
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            _("Важные даты"),
            {"fields": ("last_login", "date_joined", "created_at", "updated_at")},
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "email",
                    "phone",
                    "role",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    readonly_fields = ("created_at", "updated_at", "last_login", "date_joined")

    def save_model(self, request, obj, form, change):
        """Сохранение модели пользователя и создание профиля для нового пользователя"""
        super().save_model(request, obj, form, change)
        if not change:
            UserProfile.objects.get_or_create(user=obj)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Админский интерфейс для модели UserProfile"""

    list_display = ("user", "city", "newsletter_subscription", "sms_notifications")
    list_filter = ("newsletter_subscription", "sms_notifications", "city")
    search_fields = ("user__username", "user__email", "address", "city")
    raw_id_fields = ("user",)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    """Админский интерфейс для модели ContactMessage"""

    list_display = ("name", "email", "subject", "created_at", "is_read", "is_responded")
    list_filter = ("is_read", "is_responded", "created_at")
    search_fields = ("name", "email", "subject", "message")
    readonly_fields = ("created_at", "ip_address", "user_agent")
    list_editable = ("is_read", "is_responded")
    date_hierarchy = "created_at"

    fieldsets = (
        (
            _("Информация о сообщении"),
            {"fields": ("name", "email", "phone", "subject", "message")},
        ),
        (_("Статус"), {"fields": ("is_read", "is_responded")}),
        (
            _("Техническая информация"),
            {
                "fields": ("ip_address", "user_agent", "created_at"),
                "classes": ("collapse",),
            },
        ),
    )
