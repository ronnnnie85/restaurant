from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views.generic import CreateView, TemplateView, DetailView, View, FormView
from django.urls import reverse_lazy
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Reservation, Notification
from .forms import ReservationForm, ReservationCancelForm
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
            message=f'Ваше бронирование на {self.object.reservation_datetime.strftime("%d.%m.%Y %H:%M")} создано и ожидает подтверждения.',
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
    form_class = ReservationForm  # Используем ту же форму, но для проверки

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        """После проверки доступности перенаправляем на создание бронирования."""
        # Сохраняем параметры в сессии
        reservation_date = form.cleaned_data.get("reservation_date")
        reservation_time = form.cleaned_data.get("reservation_time")
        table = form.cleaned_data.get("table")

        if reservation_date and reservation_time and table:
            self.request.session["selected_table_id"] = table.id
            self.request.session["selected_date"] = reservation_date.strftime(
                "%Y-%m-%d"
            )
            self.request.session["selected_time"] = reservation_time.strftime("%H:%M")

        return redirect("reservations:create")


class MyReservationsView(LoginRequiredMixin, TemplateView):
    """Представление для просмотра своих бронирований."""

    template_name = "reservations/my_reservations.html"

    def get_context_data(self, **kwargs):
        """Получаем все бронирования пользователя."""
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
            count = user.notifications.filter(is_read=False).update(is_read=True)
            if count > 0:
                messages.success(
                    self.request, f"Все уведомления ({count}) отмечены как прочитанные."
                )

        # Получаем бронирования с фильтрацией по статусу
        status_filter = self.request.GET.get("status", "all")
        reservations = (
            user.reservations.all()
            .select_related("table")
            .order_by("-reservation_datetime")
        )

        if status_filter != "all":
            reservations = reservations.filter(status=status_filter)

        # Получаем даты для фильтрации
        date_from = self.request.GET.get("date_from")
        date_to = self.request.GET.get("date_to")

        if date_from:
            try:
                from_date = datetime.strptime(date_from, "%Y-%m-%d").date()
                reservations = reservations.filter(
                    reservation_datetime__date__gte=from_date
                )
                context["date_from"] = date_from
            except ValueError:
                messages.error(self.request, 'Неверный формат даты "от".')

        if date_to:
            try:
                to_date = datetime.strptime(date_to, "%Y-%m-%d").date()
                reservations = reservations.filter(
                    reservation_datetime__date__lte=to_date
                )
                context["date_to"] = date_to
            except ValueError:
                messages.error(self.request, 'Неверный формат даты "до".')

        # Пагинация
        page_number = self.request.GET.get("page", 1)
        paginator = Paginator(reservations, 10)

        try:
            page_obj = paginator.page(page_number)
        except PageNotAnInteger:
            page_obj = paginator.page(1)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages)

        # Статистика
        total_reservations = user.reservations.count()
        pending_reservations = user.reservations.filter(status="pending").count()
        confirmed_reservations = user.reservations.filter(status="confirmed").count()
        upcoming_reservations = user.reservations.filter(
            status__in=["pending", "confirmed"],
            reservation_datetime__gte=timezone.now(),
        ).count()

        # Уведомления
        show_notifications = self.request.GET.get("show_notifications", False)
        if show_notifications:
            # Помечаем все как прочитанные при явном запросе показа
            unread_count = user.notifications.filter(is_read=False).count()
            if unread_count > 0:
                user.notifications.filter(is_read=False).update(is_read=True)
                messages.info(
                    self.request,
                    f"Помечено как прочитанные: {unread_count} уведомлений",
                )

        # Получаем уведомления для отображения
        notifications = user.notifications.all().order_by("-created_at")[:10]
        unread_count = user.notifications.filter(is_read=False).count()

        context.update(
            {
                "page_obj": page_obj,
                "reservations": page_obj.object_list,
                "status_filter": status_filter,
                "date_from": date_from,
                "date_to": date_to,
                "status_choices": [
                    ("all", "Все бронирования"),
                    ("pending", "Ожидание подтверждения"),
                    ("confirmed", "Подтвержденные"),
                    ("cancelled", "Отмененные"),
                    ("completed", "Завершенные"),
                ],
                "notifications": notifications,
                "unread_count": unread_count,
                "show_notifications": show_notifications,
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
            }
        )

        return context

    def post(self, request, *args, **kwargs):
        """Обработка POST запросов (отмена бронирования со страницы списка)."""
        user = request.user
        reservation_id = request.POST.get("reservation_id")
        cancel_reason = request.POST.get("cancel_reason", "")

        if reservation_id:
            try:
                reservation = Reservation.objects.get(id=reservation_id, user=user)

                if reservation.can_be_cancelled():
                    reservation.status = "cancelled"
                    reservation.save()

                    # Создаем уведомление об отмене
                    Notification.objects.create(
                        user=user,
                        reservation=reservation,
                        notification_type="reservation_cancellation",
                        title="Бронирование отменено",
                        message=f'Ваше бронирование на {reservation.reservation_datetime.strftime("%d.%m.%Y %H:%M")} отменено.',
                    )

                    # Добавляем причину отмены, если указана
                    if cancel_reason:
                        reservation.special_requests = f"Причина отмены: {cancel_reason}\n\n{reservation.special_requests or ''}"
                        reservation.save()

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
            cancel_form = ReservationCancelForm(request.POST, reservation=self.object)
            if cancel_form.is_valid():
                if self.object.cancel():
                    # Создаем уведомление об отмене
                    Notification.objects.create(
                        user=request.user,
                        reservation=self.object,
                        notification_type="reservation_cancellation",
                        title="Бронирование отменено",
                        message=f'Ваше бронирование на {self.object.reservation_datetime.strftime("%d.%m.%Y %H:%M")} отменено.',
                    )
                    messages.success(request, "Бронирование успешно отменено.")
                    return redirect("reservations:my_reservations")
                else:
                    messages.error(request, "Невозможно отменить это бронирование.")
                    return redirect("reservations:detail", pk=self.object.pk)
        return self.render_to_response(self.get_context_data(cancel_form=cancel_form))


class CancelReservationView(LoginRequiredMixin, View):
    """Представление для отмены бронирования."""

    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, pk=pk, user=request.user)

        if reservation.can_be_cancelled():
            reservation.status = "cancelled"
            reservation.save()

            # Создаем уведомление об отмене
            Notification.objects.create(
                user=request.user,
                reservation=reservation,
                notification_type="reservation_cancellation",
                title="Бронирование отменено",
                message=f'Ваше бронирование на {reservation.reservation_datetime.strftime("%d.%m.%Y %H:%M")} отменено.',
            )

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
        import calendar

        cal = calendar.monthcalendar(year, month)

        # Получаем бронирования пользователя на этот месяц
        first_day = timezone.make_aware(datetime(year, month, 1))
        if month == 12:
            last_day = timezone.make_aware(datetime(year + 1, 1, 1))
        else:
            last_day = timezone.make_aware(datetime(year, month + 1, 1))

        reservations = Reservation.objects.filter(
            user=self.request.user,
            reservation_datetime__gte=first_day,
            reservation_datetime__lt=last_day,
        ).order_by("reservation_datetime")

        # Группируем бронирования по дням
        reservations_by_day = {}
        for res in reservations:
            day = res.reservation_datetime.day
            if day not in reservations_by_day:
                reservations_by_day[day] = []
            reservations_by_day[day].append(res)

        # Статистика по статусам
        status_counts = {}
        for status_code, status_name in Reservation.STATUS_CHOICES:
            count = Reservation.objects.filter(
                user=self.request.user, status=status_code
            ).count()
            status_counts[status_code] = {"name": status_name, "count": count}

        context["status_counts"] = status_counts

        context.update(
            {
                "calendar": cal,
                "year": year,
                "month": month,
                "month_name": calendar.month_name[month],
                "prev_month": month - 1 if month > 1 else 12,
                "prev_year": year if month > 1 else year - 1,
                "next_month": month + 1 if month < 12 else 1,
                "next_year": year if month < 12 else year + 1,
                "reservations_by_day": reservations_by_day,
                "today": today,
            }
        )

        return context


class NotificationsView(LoginRequiredMixin, TemplateView):
    """Страница с уведомлениями."""

    template_name = "reservations/notifications.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Получаем все уведомления
        notifications = user.notifications.all().order_by("-created_at")

        # Помечаем как прочитанные при просмотре
        user.notifications.filter(is_read=False).update(is_read=True)

        # Пагинация
        from django.core.paginator import Paginator

        paginator = Paginator(notifications, 20)
        page_number = self.request.GET.get("page")
        page_obj = paginator.get_page(page_number)

        context.update(
            {
                "page_obj": page_obj,
                "notifications": page_obj.object_list,
                "unread_count": 0,  # Все теперь прочитаны
            }
        )

        return context
