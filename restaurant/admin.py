from django.contrib import admin
from django.utils.html import format_html

from .models import RestaurantInfo, Table, MenuCategory, MenuItem, AboutPageContent


@admin.register(RestaurantInfo)
class RestaurantInfoAdmin(admin.ModelAdmin):
    """Админский интерфейс для модели RestaurantInfo"""

    list_display = ("name", "phone", "email", "updated_at")
    readonly_fields = ("created_at", "updated_at")

    def has_add_permission(self, request):
        """Ограничивает создание новых записей только до первого объекта"""
        return not RestaurantInfo.objects.exists()


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    """Админский интерфейс для модели Table"""

    list_display = (
        "number",
        "capacity",
        "zone",
        "is_active",
    )
    list_filter = ("zone", "is_active")
    search_fields = ("number", "description")
    list_editable = ("is_active",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(MenuCategory)
class MenuCategoryAdmin(admin.ModelAdmin):
    """Админский интерфейс для модели MenuCategory"""

    list_display = ("name", "order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    list_editable = ("order", "is_active")


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    """Админский интерфейс для модели MenuItem"""

    list_display = ("name", "category", "price", "is_available", "order", "has_image")
    list_filter = ("category", "is_available")
    search_fields = ("name", "description")
    list_editable = ("price", "is_available", "order")
    readonly_fields = ("created_at", "updated_at", "image_preview")
    fieldsets = (
        (
            "Основная информация",
            {"fields": ("name", "category", "description", "price", "weight")},
        ),
        (
            "Изображение",
            {"fields": ("image", "image_preview"), "classes": ("collapse",)},
        ),
        ("Настройки", {"fields": ("is_available", "order")}),
        ("Даты", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    def has_image(self, obj):
        """Проверка наличия изображения у элемента меню"""
        return bool(obj.image)

    has_image.boolean = True
    has_image.short_description = "Есть фото"

    def image_preview(self, obj):
        """Предварительный просмотр изображения элемента меню"""
        if obj.image:
            return format_html(
                '<img src="{}" width="150" height="150" />', obj.image.url
            )
        return "Нет изображения"

    image_preview.short_description = "Превью"


@admin.register(AboutPageContent)
class AboutPageContentAdmin(admin.ModelAdmin):
    """Админский интерфейс для контента страницы 'О ресторане'."""

    list_display = ('history_title', 'mission_title', 'team_title', 'updated_at')
    list_filter = ('updated_at',)  # Добавляем фильтрацию по дате обновления
    search_fields = ('history_title', 'mission_title', 'team_title', 'history_text', 'mission_text', 'team_text')  # Поиск по этим полям
    readonly_fields = ('created_at', 'updated_at')  # Только для чтения даты создания и обновления

    def has_add_permission(self, request):
        """Разрешаем создать только одну запись"""
        return not AboutPageContent.objects.exists()

    def has_delete_permission(self, request, obj=None):
        """Запрещаем удаление записи"""
        return False