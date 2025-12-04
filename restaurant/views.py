from django.views.generic import TemplateView, ListView
from django.db.models import Q
from .models import RestaurantInfo, Table, MenuCategory, MenuItem
from .forms import TableSearchForm


class HomeView(TemplateView):
    template_name = 'restaurant/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant_info'] = RestaurantInfo.objects.first()
        context['categories'] = MenuCategory.objects.filter(is_active=True).order_by('order')[:3]
        context['tables'] = Table.objects.filter(is_active=True).order_by('zone')[:4]
        return context


class TablesView(ListView):
    model = Table
    template_name = 'restaurant/tables.html'
    context_object_name = 'tables'

    def get_queryset(self):
        return Table.objects.filter(is_active=True).order_by('zone', 'number')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = TableSearchForm()
        return context


class TableAvailabilityView(TemplateView):
    template_name = 'restaurant/availability.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        date_str = self.request.GET.get('date')
        time_str = self.request.GET.get('time')
        guests = self.request.GET.get('guests', 2)

        available_tables = []
        selected_date = None
        selected_time = None

        if date_str and time_str:
            try:
                from datetime import datetime
                from django.utils import timezone
                from datetime import timedelta
                from reservations.models import Reservation

                selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                selected_time = datetime.strptime(time_str, '%H:%M').time()
                guests = int(guests)

                reservation_datetime = timezone.make_aware(
                    datetime.combine(selected_date, selected_time)
                )

                start_time = reservation_datetime - timedelta(hours=2)
                end_time = reservation_datetime + timedelta(hours=2)

                booked_tables = Reservation.objects.filter(
                    reservation_datetime__range=(start_time, end_time),
                    status__in=['pending', 'confirmed']
                ).values_list('table_id', flat=True)

                available_tables = Table.objects.filter(
                    is_active=True,
                    min_guests__lte=guests,
                    max_guests__gte=guests
                ).exclude(
                    id__in=booked_tables
                ).order_by('zone', 'capacity')

            except (ValueError, TypeError):
                pass

        context['available_tables'] = available_tables
        context['selected_date'] = selected_date
        context['selected_time'] = selected_time
        context['guests'] = guests
        context['search_form'] = TableSearchForm(
            initial={
                'date': date_str,
                'time': time_str,
                'guests': guests
            }
        )

        return context


class MenuView(TemplateView):
    template_name = 'restaurant/menu.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        categories = MenuCategory.objects.filter(
            is_active=True
        ).prefetch_related(
            'items'
        ).order_by('order')

        context['categories'] = categories

        # Получаем все блюда с изображениями для слайдера или другого отображения
        featured_items = MenuItem.objects.filter(
            is_available=True,
            image__isnull=False
        ).order_by('?')[:6]  # 6 случайных блюд с изображениями

        context['featured_items'] = featured_items
        return context
