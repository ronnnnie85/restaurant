from django.views.generic import TemplateView, ListView
from datetime import datetime, timedelta
from django.utils import timezone
from reservations.models import Reservation
from .models import RestaurantInfo, Table, MenuCategory, MenuItem, AboutPageContent
from .forms import TableSearchForm


class BaseView(TemplateView):
    """Базовый класс для всех представлений, чтобы передавать restaurant_info во все шаблоны."""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class HomeView(BaseView):
    """Главная страница ресторана, отображает информацию о ресторане, категориях меню, столах и популярных блюдах"""

    template_name = "restaurant/home.html"

    def get_context_data(self, **kwargs):
        """Добавление контекста для главной страницы"""
        context = super().get_context_data(**kwargs)

        # Информация о ресторане с fallback
        restaurant_info = RestaurantInfo.objects.first()
        if not restaurant_info:
            restaurant_info = RestaurantInfo(
                name="Ресторан",
                description="Описание ресторана",
                address="Адрес не указан",
                phone="+7 (000) 000-00-00",
                email="info@restaurant.com",
                opening_hours="12:00 - 23:00",
            )

        # Категории меню (несколько для блока на главной)
        categories = MenuCategory.objects.filter(is_active=True).order_by("order")[:3]
        if not categories.exists():
            categories = []

        # Столики (несколько для превью)
        tables = Table.objects.filter(is_active=True).order_by("zone")[:4]
        if not tables.exists():
            tables = []

        # 🔥 Популярные блюда на главной:
        featured_items = (
            MenuItem.objects.filter(is_available=True, image__isnull=False)
            .select_related("category")
            .order_by("?")[:6]  # случайные 6
        )

        context["restaurant_info"] = restaurant_info
        context["categories"] = categories
        context["tables"] = tables
        context["featured_items"] = featured_items
        return context


class TablesView(ListView):
    """Страница с доступными столами ресторана"""

    model = Table
    template_name = "restaurant/tables.html"
    context_object_name = "tables"

    def get_queryset(self):
        """Возвращает список активных столов, отсортированных по зоне и номеру"""
        return Table.objects.filter(is_active=True).order_by("zone", "number")

    def get_context_data(self, **kwargs):
        """Добавляет форму поиска столов в контекст"""
        context = super().get_context_data(**kwargs)
        context["search_form"] = TableSearchForm()
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class TableAvailabilityView(BaseView):
    """Страница для проверки доступности столов по выбранной дате, времени и количеству гостей"""

    template_name = "restaurant/availability.html"

    def get_context_data(self, **kwargs):
        """Добавление контекста с доступными столами, выбранной датой и временем"""
        context = super().get_context_data(**kwargs)

        date_str = self.request.GET.get("date")
        time_str = self.request.GET.get("time")
        guests = self.request.GET.get("guests", 2)

        available_tables = []
        selected_date = None
        selected_time = None
        error_message = None

        if date_str and time_str:
            try:
                selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                selected_time = datetime.strptime(time_str, "%H:%M").time()
                guests = int(guests)

                # Проверка даты
                if selected_date < timezone.now().date():
                    error_message = "Дата не может быть в прошлом"
                elif selected_date > timezone.now().date() + timedelta(days=365):
                    error_message = "Бронирование возможно не более чем на год вперед"
                # Проверка времени
                elif (
                    selected_time < datetime.strptime("12:00", "%H:%M").time()
                    or selected_time > datetime.strptime("22:00", "%H:%M").time()
                ):
                    error_message = "Ресторан работает с 12:00 до 23:00"
                else:
                    reservation_datetime = timezone.make_aware(
                        datetime.combine(selected_date, selected_time)
                    )

                    start_time = reservation_datetime - timedelta(hours=2)
                    end_time = reservation_datetime + timedelta(hours=2)

                    booked_tables = Reservation.objects.filter(
                        reservation_datetime__range=(start_time, end_time),
                        status__in=["pending", "confirmed"],
                    ).values_list("table_id", flat=True)

                    available_tables = (
                        Table.objects.filter(
                            is_active=True,
                            min_guests__lte=guests,
                            max_guests__gte=guests,
                        )
                        .exclude(id__in=booked_tables)
                        .order_by("zone", "capacity")
                    )

            except ValueError as e:
                error_message = f"Неверный формат данных: {str(e)}"
            except TypeError as e:
                error_message = f"Ошибка типа данных: {str(e)}"
            except Exception as e:
                error_message = f"Произошла ошибка: {str(e)}"

        context["available_tables"] = available_tables
        context["selected_date"] = selected_date
        context["selected_time"] = selected_time
        context["guests"] = guests
        context["error_message"] = error_message
        context["search_form"] = TableSearchForm(
            initial={"date": date_str, "time": time_str, "guests": guests}
        )

        return context


class MenuView(BaseView):
    """Страница меню ресторана с категориями и популярными блюдами"""

    template_name = "restaurant/menu.html"

    def get_context_data(self, **kwargs):
        """Добавление контекста с категориями и блюдами меню"""
        context = super().get_context_data(**kwargs)

        categories = (
            MenuCategory.objects.filter(is_active=True)
            .prefetch_related("items")
            .order_by("order")
        )

        # Проверяем, есть ли блюда в категориях
        categories_with_items = []
        for category in categories:
            items = category.items.filter(is_available=True)
            if items.exists():
                category.available_items = items
                categories_with_items.append(category)

        # Популярные блюда с картинками для страницы меню
        featured_items = MenuItem.objects.filter(
            is_available=True, image__isnull=False
        ).order_by("?")[:6]

        context["categories"] = categories_with_items
        context["featured_items"] = featured_items
        context["has_menu"] = bool(categories_with_items)

        return context


class AboutPageView(BaseView):
    """Страница 'О ресторане'."""

    template_name = "restaurant/about.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Получаем информацию о ресторане для страницы 'О ресторане'
        about_content = AboutPageContent.objects.first()
        context['about_content'] = about_content

        return context