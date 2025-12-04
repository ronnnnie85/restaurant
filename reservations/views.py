from datetime import datetime, timedelta
import calendar

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, TemplateView, DetailView, View, FormView

from .forms import ReservationForm, ReservationCancelForm
from .models import Reservation, Notification
from restaurant.models import Table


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
                f'Ваше бронирование на '
                f'{self.object.reservation_datetime.strftime("%d.%m.%Y %H:%M")} '
                f'создано и ожидает подтверждения.'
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


class MyReservationsView(LoginRequiredMixin, TemplateView):
    """Страница 'Мои бронирования'."""

    template_name = "reservations/my_reservations.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Все бронирования пользователя
        reservations = (
            Reservation.objects.filter(user=user)
            .select_related("table")
            .order_by("-reservation_datetime")
        )

        # Пагинация
        paginator = Paginator(reservations, 10)
        page_number = self.request.GET.get("page")
        page_obj = paginator.get_page(page_number)

        # Статистика по статусам
        status_counts = {
            status: reservations.filter(status=status).count()
            for status, _ in Reservation.STATUS_CHOICES
        }

        # Уведомления (для виджета на странице)
        notifications_qs = user.notifications.all().order_by("-created_at")
        unread_notifications = notifications_qs.filter(is_read=False)
        unread_count = unread_notifications.count()

        # Обработка действий с уведомлениями (GET)
        action = self.request.GET.get("action")
        notification_id = self.request.GET.get("notification_id")

        if action == "read_all":
            unread_notifications.update(is_read=True)
            messages.success(self.request, "Все уведомления отмечены как прочитанные.")
            return redirect("reservations:my_reservations")
        elif action == "read" and notification_id:
            try:
                notification = notifications_qs.get(id=notification_id)
                notification.mark_as_read()
                messages.success(self.request, "Уведомление отмечено как прочитанное.")
                return redirect("reservations:my_reservations")
            except Notification.DoesNotExist:
                messages.error(self.request, "Уведомление не найдено.")

        context.update(
            {
                "page_obj": page_obj,
                "reservations": page_obj.object_list,
                "status_counts": status_counts,
                # отдаём STATUS_COLORS в шаблон
                "STATUS_COLORS": Reservation.STATUS_COLORS,
                "notifications": notifications_qs[:5],
                "unread_notifications": unread_notifications[:5],
                "unread_count": unread_count,
            }
        )
        return context

    def post(self, request, *args, **kwargs):
        """Отмена бронирования с причиной через модельный метод cancel()."""
        user = request.user
        reservation_id = request.POST.get("reservation_id")
        cancel_reason = request.POST.get("cancel_reason", "").strip()

        if reservation_id:
            try:
                reservation = Reservation.objects.get(id=reservation_id, user=user)

                if reservation.cancel(user=user, reason=cancel_reason):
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
        return Reservation.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["cancel_form"] = ReservationCancelForm(reservation=self.object)
        context["can_cancel"] = self.object.can_be_cancelled()
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if "cancel" in request.POST:
            cancel_form = ReservationCancelForm(
                request.POST, reservation=self.object
            )
            if cancel_form.is_valid():
                reason = cancel_form.cleaned_data.get("reason", "")
                if self.object.cancel(user=request.user, reason=reason):
                    messages.success(request, "Бронирование успешно отменено.")
                    return redirect("reservations:my_reservations")
                else:
                    messages.error(request, "Невозможно отменить это бронирование.")
                    return redirect("reservations:detail", pk=self.object.pk)
        else:
            cancel_form = ReservationCancelForm(reservation=self.object)

        return self.render_to_response(self.get_context_data(cancel_form=cancel_form))


class CancelReservationView(LoginRequiredMixin, View):
    """Отдельное представление для отмены бронирования по кнопке."""

    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, pk=pk, user=request.user)

        if reservation.cancel(user=request.user):
            messages.success(request, "Бронирование успешно отменено.")
        else:
            messages.error(request, "Невозможно отменить это бронирование.")

        return redirect("reservations:my_reservations")


class ReservationCalendarView(LoginRequiredMixin, TemplateView):
    """Календарь бронирований."""

    template_name = "reservations/calendar.html"

    def get_context_data(self, **kwargs):
        """Создаем календарь с бронированиями."""
        context = super().get_context_data(**kwargs)

        # Получаем месяц и год из параметров
        today = datetime.today()
        year = int(self.request.GET.get("year", today.year))
        month = int(self.request.GET.get("month", today.month))

        # Создаем календарь
        cal = calendar.monthcalendar(year, month)

        # Бронирования пользователя в этом месяце
        start_date = datetime(year, month, 1, tzinfo=timezone.get_current_timezone())
        if month == 12:
            end_date = datetime(year + 1, 1, 1, tzinfo=timezone.get_current_timezone())
        else:
            end_date = datetime(year, month + 1, 1, tzinfo=timezone.get_current_timezone())

        reservations = (
            Reservation.objects.filter(
                user=self.request.user,
                reservation_datetime__gte=start_date,
                reservation_datetime__lt=end_date,
            )
            .select_related("table")
            .order_by("reservation_datetime")
        )

        # Группируем по дням
        reservations_by_day = {}
        status_counts = {status: 0 for status, _ in Reservation.STATUS_CHOICES}

        for res in reservations:
            day = res.reservation_datetime.day
            reservations_by_day.setdefault(day, []).append(res)
            status_counts[res.status] = status_counts.get(res.status, 0) + 1

        context.update(
            {
                "calendar": cal,
                "year": year,
                "month": month,
                "reservations_by_day": reservations_by_day,
                "status_counts": status_counts,
                # словарь цветов для шаблона
                "STATUS_COLORS": Reservation.STATUS_COLORS,
            }
        )
        return context


class NotificationsView(LoginRequiredMixin, TemplateView):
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
                messages.success(
                    self.request, "Уведомление отмечено как прочитанное."
                )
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
