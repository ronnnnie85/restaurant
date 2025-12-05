from datetime import datetime, timedelta
import calendar

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, TemplateView, DetailView, View, FormView

from restaurant.views import BaseView
from .forms import ReservationForm, ReservationCancelForm
from .models import Reservation, Notification
from restaurant.models import Table, RestaurantInfo


class CreateReservationView(LoginRequiredMixin, CreateView):
    """Представление для создания бронирования."""

    model = Reservation
    form_class = ReservationForm
    template_name = "reservations/create.html"
    success_url = reverse_lazy("reservations:my_reservations")

    def get_form_kwargs(self):
        """Добавляем пользователя и параметры в форму."""
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user

        # Получаем параметры из GET или сессии
        table_id = self.request.GET.get("table_id") or self.request.session.get(
            "selected_table_id"
        )
        reservation_date = self.request.GET.get("date") or self.request.session.get(
            "selected_date"
        )
        reservation_time = self.request.GET.get("time") or self.request.session.get(
            "selected_time"
        )

        if table_id and reservation_date and reservation_time:
            kwargs["table_id"] = table_id
            kwargs["reservation_date"] = reservation_date
            kwargs["reservation_time"] = reservation_time

        return kwargs

    def get_context_data(self, **kwargs):
        """Добавляем информацию о выбранном столике."""
        context = super().get_context_data(**kwargs)

        table_id = self.request.GET.get("table_id") or self.request.session.get(
            "selected_table_id"
        )
        if table_id:
            try:
                table = Table.objects.get(id=table_id, is_active=True)
                context["selected_table"] = table
            except Table.DoesNotExist:
                messages.error(self.request, "Выбранный столик не найден")
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context

    def form_valid(self, form):
        """Обработка успешного создания бронирования."""
        response = super().form_valid(form)

        # Создаем уведомление
        Notification.objects.create(
            user=self.request.user,
            reservation=self.object,
            notification_type="reservation_confirmation",
            title="Бронирование создано",
            message=(
                f"Ваше бронирование на "
                f'{self.object.reservation_datetime.strftime("%d.%m.%Y %H:%M")} '
                f"создано и ожидает подтверждения."
            ),
        )

        messages.success(
            self.request,
            "Бронирование успешно создано! Мы свяжемся с вами для подтверждения.",
        )

        return response

    def form_invalid(self, form):
        """Обработка ошибок в форме."""
        messages.error(self.request, "Пожалуйста, исправьте ошибки в форме.")
        return super().form_invalid(form)


class CheckAvailabilityView(LoginRequiredMixin, FormView):
    """Проверка доступности столиков (отдельная страница)."""

    template_name = "reservations/check_availability.html"
    form_class = ReservationForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        reservation_datetime = form.cleaned_data["reservation_datetime"]
        guests = form.cleaned_data["guests"]

        start_time = reservation_datetime - timedelta(hours=2)
        end_time = reservation_datetime + timedelta(hours=2)

        booked_tables = Reservation.objects.filter(
            reservation_datetime__range=(start_time, end_time)
        ).values_list("table_id", flat=True)

        available_tables = Table.objects.filter(
            capacity__gte=guests, is_active=True
        ).exclude(id__in=booked_tables)

        context = self.get_context_data(form=form)
        context["available_tables"] = available_tables
        context["reservation_datetime"] = reservation_datetime
        context["guests"] = guests

        if not available_tables:
            messages.warning(
                self.request, "К сожалению, на выбранное время свободных столиков нет."
            )

        return render(self.request, self.template_name, context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class MyReservationsView(LoginRequiredMixin, BaseView):
    """Представление для просмотра бронирований (для клиентов и персонала)."""

    template_name = "reservations/my_reservations.html"

    def get_context_data(self, **kwargs):
        """Получаем бронирования: все для персонала, свои для клиента."""
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Обработка действия с уведомлениями
        action = self.request.GET.get("action")
        notification_id = self.request.GET.get("notification_id")

        if action == "read" and notification_id:
            try:
                notification = Notification.objects.get(id=notification_id, user=user)
                notification.is_read = True
                notification.save()
                messages.success(self.request, "Уведомление отмечено как прочитанное.")
            except Notification.DoesNotExist:
                messages.error(self.request, "Уведомление не найдено.")
        elif action == "read_all":
            user.notifications.filter(is_read=False).update(is_read=True)
            messages.success(self.request, "Все уведомления отмечены как прочитанные.")

        # Базовый queryset:
        # - для персонала: все бронирования
        # - для клиента: только свои
        if user.is_staff_member:
            base_qs = Reservation.objects.select_related("table", "user")
        else:
            base_qs = user.reservations.select_related("table")

        # Фильтры по статусу и датам
        status_filter = self.request.GET.get("status", "all")
        date_from_str = self.request.GET.get("date_from")
        date_to_str = self.request.GET.get("date_to")

        reservations_qs = base_qs

        if status_filter != "all":
            reservations_qs = reservations_qs.filter(status=status_filter)

        if date_from_str:
            try:
                date_from = datetime.strptime(date_from_str, "%Y-%m-%d").date()
                reservations_qs = reservations_qs.filter(
                    reservation_datetime__date__gte=date_from
                )
            except ValueError:
                messages.error(self.request, "Некорректная дата начала.")

        if date_to_str:
            try:
                date_to = datetime.strptime(date_to_str, "%Y-%m-%d").date()
                reservations_qs = reservations_qs.filter(
                    reservation_datetime__date__lte=date_to
                )
            except ValueError:
                messages.error(self.request, "Некорректная дата окончания.")

        reservations_qs = reservations_qs.order_by("-reservation_datetime")

        # Пагинация
        paginator = Paginator(reservations_qs, 10)
        page_number = self.request.GET.get("page")
        page_obj = paginator.get_page(page_number)

        # Статистика: для персонала по всем, для клиента по своим
        stats_qs = base_qs
        total_reservations = stats_qs.count()
        pending_reservations = stats_qs.filter(status="pending").count()
        confirmed_reservations = stats_qs.filter(status="confirmed").count()
        upcoming_reservations = stats_qs.filter(
            status__in=["pending", "confirmed"],
            reservation_datetime__gte=timezone.now(),
        ).count()

        # Уведомления пользователя (для шапки и блока уведомлений)
        unread_notifications = user.notifications.filter(is_read=False)[:5]
        unread_count = user.notifications.filter(is_read=False).count()

        context.update(
            {
                "reservations": page_obj.object_list,
                "page_obj": page_obj,
                "status_filter": status_filter,
                "date_from": date_from_str,
                "date_to": date_to_str,
                "total_reservations": total_reservations,
                "pending_reservations": pending_reservations,
                "confirmed_reservations": confirmed_reservations,
                "upcoming_reservations": upcoming_reservations,
                "today": timezone.now().date(),
                "STATUS_COLORS": {
                    "pending": "warning",
                    "confirmed": "success",
                    "cancelled": "danger",
                    "completed": "info",
                },
                "unread_notifications": unread_notifications,
                "unread_count": unread_count,
                "is_staff_view": user.is_staff_member,
            }
        )

        return context

    def post(self, request, *args, **kwargs):
        """Отмена бронирования со страницы списка (клиент и персонал)."""
        user = request.user
        reservation_id = request.POST.get("reservation_id")
        cancel_reason = request.POST.get("cancel_reason", "")

        if reservation_id:
            # Персонал может отменять любое бронирование, клиент — только своё
            if user.is_staff_member:
                qs = Reservation.objects.all()
            else:
                qs = Reservation.objects.filter(user=user)

            try:
                reservation = qs.get(id=reservation_id)

                if reservation.can_be_cancelled():
                    reservation.status = "cancelled"
                    reservation.save()

                    # Причина отмены
                    if cancel_reason:
                        reservation.special_requests = (
                            f"Причина отмены: {cancel_reason}\n\n"
                            f"{reservation.special_requests or ''}"
                        )
                        reservation.save()

                    # Уведомляем **клиента**, а не того, кто выполняет действие
                    Notification.objects.create(
                        user=reservation.user,
                        reservation=reservation,
                        notification_type="reservation_cancellation",
                        title="Бронирование отменено",
                        message=(
                            f"Ваше бронирование на "
                            f'{reservation.reservation_datetime.strftime("%d.%m.%Y %H:%M")} отменено.'
                        ),
                    )

                    messages.success(request, "Бронирование успешно отменено.")
                else:
                    messages.error(request, "Невозможно отменить это бронирование.")
            except Reservation.DoesNotExist:
                messages.error(request, "Бронирование не найдено.")

        return redirect("reservations:my_reservations")


class ReservationDetailView(LoginRequiredMixin, DetailView):
    """Детальное представление бронирования."""

    model = Reservation
    template_name = "reservations/detail.html"
    context_object_name = "reservation"

    def get_queryset(self):
        """
        Клиент видит только свои бронирования.
        Персонал видит все.
        """
        qs = Reservation.objects.all()
        if not self.request.user.is_staff_member:
            qs = qs.filter(user=self.request.user)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        reservation = self.object

        context["cancel_form"] = ReservationCancelForm(reservation=reservation)
        context["can_cancel"] = reservation.can_be_cancelled()
        context["can_confirm"] = (
            self.request.user.is_staff_member and reservation.status == "pending"
        )
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        # Отмена (клиент или персонал)
        if "cancel" in request.POST:
            cancel_form = ReservationCancelForm(request.POST, reservation=self.object)
            if cancel_form.is_valid():
                if self.object.cancel():
                    # Уведомляем клиента
                    Notification.objects.create(
                        user=self.object.user,
                        reservation=self.object,
                        notification_type="reservation_cancellation",
                        title="Бронирование отменено",
                        message=(
                            f"Ваше бронирование на "
                            f'{self.object.reservation_datetime.strftime("%d.%m.%Y %H:%M")} отменено.'
                        ),
                    )
                    messages.success(request, "Бронирование успешно отменено.")
                    return redirect("reservations:my_reservations")
                else:
                    messages.error(request, "Невозможно отменить это бронирование.")
                    return redirect("reservations:detail", pk=self.object.pk)

        # Подтверждение (только персонал)
        if "confirm" in request.POST and request.user.is_staff_member:
            if self.object.status == "pending":
                self.object.status = "confirmed"
                self.object.save()

                Notification.objects.create(
                    user=self.object.user,
                    reservation=self.object,
                    notification_type="reservation_confirmation",
                    title="Бронирование подтверждено",
                    message=(
                        f"Ваше бронирование на "
                        f'{self.object.reservation_datetime.strftime("%d.%m.%Y %H:%M")} подтверждено персоналом ресторана.'
                    ),
                )
                messages.success(request, "Бронирование подтверждено.")
            else:
                messages.error(
                    request,
                    "Подтвердить можно только бронирование в статусе 'Ожидание'.",
                )

            return redirect("reservations:detail", pk=self.object.pk)

        # Если что-то пошло не так — просто перерисуем страницу
        cancel_form = ReservationCancelForm(
            request.POST or None, reservation=self.object
        )
        return self.render_to_response(self.get_context_data(cancel_form=cancel_form))


class CancelReservationView(LoginRequiredMixin, View):
    """Представление для отмены бронирования."""

    def post(self, request, pk):
        # Персонал может отменить любую бронь, клиент — только свою
        qs = Reservation.objects.all()
        if not request.user.is_staff_member:
            qs = qs.filter(user=request.user)

        reservation = get_object_or_404(qs, pk=pk)

        if reservation.can_be_cancelled():
            reservation.status = "cancelled"
            reservation.save()

            # Уведомляем клиента
            Notification.objects.create(
                user=reservation.user,
                reservation=reservation,
                notification_type="reservation_cancellation",
                title="Бронирование отменено",
                message=(
                    f"Ваше бронирование на "
                    f'{reservation.reservation_datetime.strftime("%d.%m.%Y %H:%M")} отменено.'
                ),
            )

            messages.success(request, "Бронирование успешно отменено.")
        else:
            messages.error(request, "Невозможно отменить это бронирование.")

        return redirect("reservations:my_reservations")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class ReservationCalendarView(LoginRequiredMixin, BaseView):
    """Календарь бронирований."""

    template_name = "reservations/calendar.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        import calendar
        from datetime import datetime

        # Текущая дата
        today = datetime.today()

        # Аккуратно парсим год/месяц из GET, падаем обратно на текущие при ошибке/пустом значении
        year_param = self.request.GET.get("year")
        month_param = self.request.GET.get("month")

        try:
            year = int(year_param) if year_param else today.year
        except (TypeError, ValueError):
            year = today.year

        try:
            month = int(month_param) if month_param else today.month
        except (TypeError, ValueError):
            month = today.month

        # Нормализуем месяц/год (на всякий случай)
        if month < 1:
            month = 1
        if month > 12:
            month = 12

        # Календарная сетка
        cal = calendar.monthcalendar(year, month)

        # Границы месяца
        tz = timezone.get_current_timezone()
        first_day = datetime(year, month, 1, tzinfo=tz)
        if month == 12:
            last_day = datetime(year + 1, 1, 1, tzinfo=tz)
        else:
            last_day = datetime(year, month + 1, 1, tzinfo=tz)

        # Бронирования: персонал видит все, клиент — только свои
        user = self.request.user
        if getattr(user, "is_staff_member", False):
            reservations_qs = Reservation.objects.filter(
                reservation_datetime__gte=first_day,
                reservation_datetime__lt=last_day,
            ).select_related("table", "user")
            stats_qs = Reservation.objects.all()
            is_staff_view = True
        else:
            reservations_qs = Reservation.objects.filter(
                user=user,
                reservation_datetime__gte=first_day,
                reservation_datetime__lt=last_day,
            ).select_related("table")
            stats_qs = Reservation.objects.filter(user=user)
            is_staff_view = False

        # Группируем по дню месяца
        reservations_by_day = {}
        for reservation in reservations_qs:
            day = reservation.reservation_datetime.day
            reservations_by_day.setdefault(day, []).append(reservation)

        # Статистика по статусам
        status_counts = {}
        for status_code, status_name in Reservation.STATUS_CHOICES:
            status_counts[status_code] = {
                "name": status_name,
                "count": stats_qs.filter(status=status_code).count(),
            }

        context.update(
            {
                "calendar": cal,
                "year": year,
                "month": month,
                "reservations_by_day": reservations_by_day,
                "status_counts": status_counts,
                "today": today.date(),
                "is_staff_view": is_staff_view,
                # Для шаблона, если используешь цвета по коду
                "STATUS_COLORS": {
                    "pending": "warning",
                    "confirmed": "success",
                    "cancelled": "danger",
                    "completed": "info",
                },
            }
        )

        return context


class NotificationsView(LoginRequiredMixin, BaseView):
    """Страница уведомлений."""

    template_name = "reservations/notifications.html"

    def _handle_get_actions(self, user):
        """Обработка GET-действий read / read_all."""
        action = self.request.GET.get("action")
        notification_id = self.request.GET.get("notification_id")

        if action == "read_all":
            updated = user.notifications.filter(is_read=False).update(is_read=True)
            if updated:
                messages.success(
                    self.request, "Все уведомления отмечены как прочитанные."
                )
            return True

        if action == "read" and notification_id:
            try:
                notification = user.notifications.get(id=notification_id)
                notification.mark_as_read()
                messages.success(self.request, "Уведомление отмечено как прочитанное.")
            except Notification.DoesNotExist:
                messages.error(self.request, "Уведомление не найдено.")
            return True

        return False

    def get_context_data(self, **kwargs):
        user = self.request.user

        # Сначала обработаем GET-действия (метка прочитанности)
        self._handle_get_actions(user)

        context = super().get_context_data(**kwargs)

        notifications_qs = user.notifications.all().order_by("-created_at")
        unread_count = notifications_qs.filter(is_read=False).count()

        # Пагинация
        page_number = self.request.GET.get("page", "1")
        paginator = Paginator(notifications_qs, 10)
        page_obj = paginator.get_page(page_number)

        context["notifications"] = page_obj.object_list
        context["page_obj"] = page_obj
        context["unread_count"] = unread_count
        return context

    def post(self, request, *args, **kwargs):
        """Обработка действий, которые ожидает JS: delete / clear_all."""
        user = request.user
        action = request.POST.get("action")
        notification_id = request.POST.get("notification_id")

        if action == "delete" and notification_id:
            try:
                notification = user.notifications.get(id=notification_id)
                notification.delete()
                messages.success(request, "Уведомление удалено.")
            except Notification.DoesNotExist:
                messages.error(request, "Уведомление не найдено.")
        elif action == "clear_all":
            count = user.notifications.count()
            if count:
                user.notifications.all().delete()
                messages.success(request, f"Удалено уведомлений: {count}")
            else:
                messages.info(request, "Нет уведомлений для удаления.")
        else:
            messages.error(request, "Некорректное действие.")

        return redirect("reservations:notifications")
