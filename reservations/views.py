from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import CreateView, TemplateView
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.http import JsonResponse
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Reservation, Notification
from .forms import ReservationForm, ReservationCancelForm
from restaurant.models import Table


@method_decorator(login_required, name='dispatch')
class CreateReservationView(CreateView):
    """Представление для создания бронирования."""

    model = Reservation
    form_class = ReservationForm
    template_name = 'reservations/create.html'
    success_url = reverse_lazy('reservations:my_reservations')

    def get_form_kwargs(self):
        """Добавляем пользователя и параметры в форму."""
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user

        table_id = self.request.GET.get('table_id') or self.request.session.get('selected_table_id')
        reservation_date = self.request.GET.get('date') or self.request.session.get('selected_date')
        reservation_time = self.request.GET.get('time') or self.request.session.get('selected_time')

        if table_id and reservation_date and reservation_time:
            kwargs['table_id'] = table_id
            kwargs['reservation_date'] = reservation_date
            kwargs['reservation_time'] = reservation_time

            self.request.session['selected_table_id'] = table_id
            self.request.session['selected_date'] = reservation_date
            self.request.session['selected_time'] = reservation_time

        return kwargs

    def get_context_data(self, **kwargs):
        """Добавляем информацию о выбранном столике."""
        context = super().get_context_data(**kwargs)

        table_id = self.request.GET.get('table_id') or self.request.session.get('selected_table_id')
        if table_id:
            try:
                table = Table.objects.get(id=table_id, is_active=True)
                context['selected_table'] = table
            except Table.DoesNotExist:
                messages.error(self.request, 'Выбранный столик не найден')

        return context

    def form_valid(self, form):
        """Обработка успешного создания бронирования."""
        response = super().form_valid(form)

        # Создаем уведомление
        Notification.objects.create(
            user=self.request.user,
            reservation=self.object,
            notification_type='reservation_confirmation',
            title='Бронирование создано',
            message=f'Ваше бронирование на {self.object.reservation_datetime.strftime("%d.%m.%Y %H:%M")} создано и ожидает подтверждения.'
        )

        # Очищаем сессию
        for key in ['selected_table_id', 'selected_date', 'selected_time']:
            if key in self.request.session:
                del self.request.session[key]

        messages.success(self.request,
                         'Бронирование успешно создано! Мы свяжемся с вами для подтверждения.')

        return response

    def form_invalid(self, form):
        """Обработка ошибок в форме."""
        messages.error(self.request, 'Пожалуйста, исправьте ошибки в форме.')
        return super().form_invalid(form)


@method_decorator(login_required, name='dispatch')
class MyReservationsView(TemplateView):
    """Представление для просмотра своих бронирований."""

    template_name = 'reservations/my_reservations.html'

    def get_context_data(self, **kwargs):
        """Получаем все бронирования пользователя."""
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Получаем бронирования с фильтрацией по статусу
        status_filter = self.request.GET.get('status', 'all')
        reservations = user.reservations.all().order_by('-reservation_datetime')

        if status_filter != 'all':
            reservations = reservations.filter(status=status_filter)

        # Пагинация
        from django.core.paginator import Paginator
        paginator = Paginator(reservations, 10)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        context['page_obj'] = page_obj
        context['reservations'] = page_obj.object_list
        context['status_filter'] = status_filter
        context['status_choices'] = [
            ('all', 'Все'),
            ('pending', 'Ожидание'),
            ('confirmed', 'Подтверждено'),
            ('cancelled', 'Отменено'),
            ('completed', 'Завершено'),
        ]

        # Непрочитанные уведомления
        notifications = user.notifications.filter(is_read=False).order_by('-created_at')[:10]
        context['notifications'] = notifications

        return context


@login_required
def reservation_detail(request, pk):
    """Детальное представление бронирования."""
    reservation = get_object_or_404(Reservation, pk=pk, user=request.user)

    if request.method == 'POST' and 'cancel' in request.POST:
        cancel_form = ReservationCancelForm(request.POST, reservation=reservation)
        if cancel_form.is_valid():
            if reservation.cancel():
                # Создаем уведомление об отмене
                Notification.objects.create(
                    user=request.user,
                    reservation=reservation,
                    notification_type='reservation_cancellation',
                    title='Бронирование отменено',
                    message=f'Ваше бронирование на {reservation.reservation_datetime.strftime("%d.%m.%Y %H:%M")} отменено.'
                )
                messages.success(request, 'Бронирование успешно отменено.')
                return redirect('reservations:my_reservations')
            else:
                messages.error(request, 'Невозможно отменить это бронирование.')
    else:
        cancel_form = ReservationCancelForm(reservation=reservation)

    context = {
        'reservation': reservation,
        'cancel_form': cancel_form,
        'can_cancel': reservation.can_be_cancelled(),
    }

    return render(request, 'reservations/detail.html', context)


@login_required
def cancel_reservation(request, pk):
    """Функция для отмены бронирования."""
    if request.method == 'POST':
        reservation = get_object_or_404(Reservation, pk=pk, user=request.user)

        if reservation.can_be_cancelled():
            reservation.status = 'cancelled'
            reservation.save()

            # Создаем уведомление об отмене
            Notification.objects.create(
                user=request.user,
                reservation=reservation,
                notification_type='reservation_cancellation',
                title='Бронирование отменено',
                message=f'Ваше бронирование на {reservation.reservation_datetime.strftime("%d.%m.%Y %H:%M")} отменено.'
            )

            messages.success(request, 'Бронирование успешно отменено.')
        else:
            messages.error(request, 'Невозможно отменить это бронирование.')

    return redirect('reservations:my_reservations')


@method_decorator(login_required, name='dispatch')
class ReservationCalendarView(TemplateView):
    """Календарь бронирований."""

    template_name = 'reservations/calendar.html'

    def get_context_data(self, **kwargs):
        """Создаем календарь с бронированиями."""
        context = super().get_context_data(**kwargs)

        # Получаем месяц и год из параметров
        today = datetime.today()
        year = int(self.request.GET.get('year', today.year))
        month = int(self.request.GET.get('month', today.month))

        # Создаем календарь
        import calendar
        cal = calendar.monthcalendar(year, month)

        # Получаем бронирования пользователя на этот месяц
        if self.request.user.is_authenticated:
            first_day = timezone.make_aware(datetime(year, month, 1))
            if month == 12:
                last_day = timezone.make_aware(datetime(year + 1, 1, 1))
            else:
                last_day = timezone.make_aware(datetime(year, month + 1, 1))

            reservations = Reservation.objects.filter(
                user=self.request.user,
                reservation_datetime__gte=first_day,
                reservation_datetime__lt=last_day
            ).order_by('reservation_datetime')

            # Группируем бронирования по дням
            reservations_by_day = {}
            for res in reservations:
                day = res.reservation_datetime.day
                if day not in reservations_by_day:
                    reservations_by_day[day] = []
                reservations_by_day[day].append(res)
        else:
            reservations_by_day = {}

        # Статистика по статусам
        if self.request.user.is_authenticated:
            status_counts = {}
            for status_code, status_name in Reservation.STATUS_CHOICES:
                count = Reservation.objects.filter(
                    user=self.request.user,
                    status=status_code
                ).count()
                status_counts[status_code] = {
                    'name': status_name,
                    'count': count
                }
            context['status_counts'] = status_counts

        context.update({
            'calendar': cal,
            'year': year,
            'month': month,
            'month_name': calendar.month_name[month],
            'prev_month': month - 1 if month > 1 else 12,
            'prev_year': year if month > 1 else year - 1,
            'next_month': month + 1 if month < 12 else 1,
            'next_year': year if month < 12 else year + 1,
            'reservations_by_day': reservations_by_day,
            'today': today,
        })

        return context


@login_required
def check_table_availability(request):
    """API endpoint для проверки доступности столика."""
    if request.method == 'GET' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        table_id = request.GET.get('table_id')
        date_str = request.GET.get('date')
        time_str = request.GET.get('time')

        try:
            table = Table.objects.get(id=table_id, is_active=True)
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            time = datetime.strptime(time_str, '%H:%M').time()

            reservation_datetime = timezone.make_aware(datetime.combine(date, time))

            # Проверяем доступность
            start_time = reservation_datetime - timedelta(hours=2)
            end_time = reservation_datetime + timedelta(hours=2)

            conflicting_reservations = Reservation.objects.filter(
                table=table,
                reservation_datetime__range=(start_time, end_time),
                status__in=['pending', 'confirmed']
            ).exists()

            return JsonResponse({
                'available': not conflicting_reservations,
                'table': {
                    'id': table.id,
                    'number': table.number,
                    'capacity': table.capacity,
                    'zone': table.get_zone_display(),
                    'min_guests': table.min_guests,
                    'max_guests': table.max_guests,
                    'price_per_hour': str(table.price_per_hour) if table.price_per_hour else None
                }
            })

        except (ValueError, Table.DoesNotExist):
            return JsonResponse({'error': 'Некорректные данные'}, status=400)

    return JsonResponse({'error': 'Метод не разрешен'}, status=405)


@login_required
def mark_notification_as_read(request, notification_id):
    """Отметить уведомление как прочитанное."""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


@login_required
def get_notifications(request):
    """Получить список уведомлений."""
    if request.method == 'GET' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        notifications = request.user.notifications.all().order_by('-created_at')[:20]

        notifications_data = []
        for notification in notifications:
            notifications_data.append({
                'id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'type': notification.notification_type,
                'is_read': notification.is_read,
                'created_at': notification.created_at.strftime('%d.%m.%Y %H:%M'),
                'reservation_id': notification.reservation.id if notification.reservation else None,
            })

        return JsonResponse({
            'notifications': notifications_data,
            'unread_count': request.user.notifications.filter(is_read=False).count()
        })

    return JsonResponse({'error': 'Метод не разрешен'}, status=405)


@login_required
def mark_all_notifications_as_read(request):
    """Отметить все уведомления как прочитанные."""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


@login_required
def quick_reservation(request):
    """Быстрое бронирование через AJAX."""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        table_id = request.POST.get('table_id')
        date_str = request.POST.get('date')
        time_str = request.POST.get('time')
        guests = request.POST.get('guests', 2)

        try:
            table = Table.objects.get(id=table_id, is_active=True)
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            time = datetime.strptime(time_str, '%H:%M').time()

            reservation_datetime = timezone.make_aware(datetime.combine(date, time))

            # Проверяем доступность
            start_time = reservation_datetime - timedelta(hours=2)
            end_time = reservation_datetime + timedelta(hours=2)

            conflicting_reservations = Reservation.objects.filter(
                table=table,
                reservation_datetime__range=(start_time, end_time),
                status__in=['pending', 'confirmed']
            ).exists()

            if conflicting_reservations:
                return JsonResponse({
                    'success': False,
                    'error': 'Этот стол уже забронирован на выбранное время'
                })

            # Создаем бронирование
            reservation = Reservation.objects.create(
                user=request.user,
                table=table,
                reservation_datetime=reservation_datetime,
                guests=int(guests),
                status='pending'
            )

            # Создаем уведомление
            Notification.objects.create(
                user=request.user,
                reservation=reservation,
                notification_type='reservation_confirmation',
                title='Быстрое бронирование создано',
                message=f'Ваше быстрое бронирование на {reservation_datetime.strftime("%d.%m.%Y %H:%M")} создано.'
            )

            return JsonResponse({
                'success': True,
                'reservation_id': reservation.id,
                'message': 'Бронирование успешно создано'
            })

        except (ValueError, Table.DoesNotExist) as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)

    return JsonResponse({'error': 'Метод не разрешен'}, status=405)
