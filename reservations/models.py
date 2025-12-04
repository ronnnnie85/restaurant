from django.db import models
from users.models import User
from restaurant.models import Table

from django.db import models
from users.models import User
from restaurant.models import Table
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Reservation(models.Model):
    """Модель бронирования столика."""

    STATUS_CHOICES = [
        ("pending", "Ожидание подтверждения"),
        ("confirmed", "Подтверждено"),
        ("cancelled", "Отменено"),
        ("completed", "Завершено"),
    ]

    user = models.ForeignKey(
        User,
        verbose_name="Пользователь",
        help_text="Пользователь, создавший бронирование",
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    table = models.ForeignKey(
        Table,
        verbose_name="Столик",
        help_text="Забронированный столик",
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    reservation_datetime = models.DateTimeField(
        verbose_name="Дата и время бронирования",
        help_text="Дата и время, на которые забронирован столик",
    )
    guests = models.PositiveIntegerField(
        verbose_name="Количество гостей",
        help_text="Количество человек для бронирования",
    )
    special_requests = models.TextField(
        verbose_name="Особые пожелания",
        help_text="Дополнительные пожелания по бронированию",
        blank=True,
        null=True,
    )
    status = models.CharField(
        verbose_name="Статус",
        help_text="Текущий статус бронирования",
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
    )
    created_at = models.DateTimeField(
        verbose_name="Дата создания",
        help_text="Дата и время создания бронирования",
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        verbose_name="Дата обновления",
        help_text="Дата и время последнего обновления",
        auto_now=True,
    )

    class Meta:
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"
        ordering = ["-reservation_datetime"]
        indexes = [
            models.Index(fields=["reservation_datetime", "status"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f'Бронирование #{self.id} - {self.user.username} - {self.reservation_datetime.strftime("%d.%m.%Y %H:%M")}'

    def can_be_cancelled(self):
        """
        Проверяет, можно ли отменить бронирование.
        Отмена возможна за 2 часа до времени бронирования.
        """
        if self.status != "pending" and self.status != "confirmed":
            return False

        time_difference = self.reservation_datetime - timezone.now()
        return time_difference.total_seconds() > 7200  # 2 часа в секундах

    def cancel(self):
        """
        Отменить бронирование.
        Возвращает True если отмена успешна, False если невозможно отменить.
        """
        if self.can_be_cancelled():
            self.status = "cancelled"
            self.save()
            return True
        return False

    def get_status_color(self):
        """
        Возвращает цвет статуса для отображения в интерфейсе.
        """
        colors = {
            "pending": "warning",  # желтый
            "confirmed": "success",  # зеленый
            "cancelled": "danger",  # красный
            "completed": "info",  # синий
        }
        return colors.get(self.status, "secondary")

    def is_upcoming(self):
        """
        Проверяет, является ли бронирование предстоящим.
        Предстоящее = статус pending или confirmed И время в будущем.
        """
        return (
            self.status in ["pending", "confirmed"]
            and self.reservation_datetime > timezone.now()
        )

    def is_past(self):
        """
        Проверяет, является ли бронирование прошедшим.
        Прошедшее = время бронирования в прошлом.
        """
        return self.reservation_datetime < timezone.now()

    def is_active(self):
        """
        Проверяет, является ли бронирование активным.
        Активное = предстоящее ИЛИ сегодняшнее бронирование в процессе.
        """
        if self.status == "cancelled":
            return False

        now = timezone.now()
        # Если бронирование сегодня и время уже наступило, но еще не прошло 3 часа
        if self.reservation_datetime.date() == now.date():
            time_difference = now - self.reservation_datetime
            return time_difference.total_seconds() < 10800  # 3 часа

        return self.is_upcoming()

    def get_time_until(self):
        """
        Возвращает время до бронирования в читаемом формате.
        Например: "через 2 дня", "завтра", "сегодня в 19:00"
        """
        if not self.is_upcoming():
            return None

        delta = self.reservation_datetime - timezone.now()
        days = delta.days
        hours = delta.seconds // 3600

        if days == 0:
            if hours < 24:
                return f"через {hours} час{'а' if 2 <= hours % 10 <= 4 and not 12 <= hours <= 14 else '' if hours % 10 == 1 and hours != 11 else 'ов'}"
            return "сегодня"
        elif days == 1:
            return "завтра"
        elif days < 7:
            return f"через {days} день{'я' if 2 <= days <= 4 else 'ей'}"
        else:
            return self.reservation_datetime.strftime("%d.%m.%Y")

    def get_duration(self):
        """
        Возвращает продолжительность бронирования.
        По умолчанию 2 часа, но может быть расширена.
        """
        # В реальном приложении это может быть поле в модели
        return timedelta(hours=2)

    def get_end_datetime(self):
        """
        Возвращает дату и время окончания бронирования.
        """
        return self.reservation_datetime + self.get_duration()

    def get_cancellation_deadline(self):
        """
        Возвращает крайний срок для отмены бронирования.
        """
        return self.reservation_datetime - timedelta(hours=2)

    def can_be_modified(self):
        """
        Проверяет, можно ли изменить бронирование.
        Изменение возможно за 3 часа до бронирования.
        """
        if self.status != "pending" and self.status != "confirmed":
            return False

        time_difference = self.reservation_datetime - timezone.now()
        return time_difference.total_seconds() > 10800  # 3 часа

    def mark_as_completed(self):
        """
        Пометить бронирование как завершенное.
        """
        if self.is_past() and self.status in ["pending", "confirmed"]:
            self.status = "completed"
            self.save()
            return True
        return False

    def get_formatted_datetime(self):
        """
        Возвращает отформатированную дату и время бронирования.
        """
        return self.reservation_datetime.strftime("%d.%m.%Y %H:%M")

    def get_formatted_date(self):
        """
        Возвращает только дату бронирования.
        """
        return self.reservation_datetime.strftime("%d.%m.%Y")

    def get_formatted_time(self):
        """
        Возвращает только время бронирования.
        """
        return self.reservation_datetime.strftime("%H:%M")

    @property
    def is_confirmed(self):
        """Является ли бронирование подтвержденным."""
        return self.status == "confirmed"

    @property
    def is_pending(self):
        """Ожидает ли бронирование подтверждения."""
        return self.status == "pending"

    @property
    def is_cancelled(self):
        """Отменено ли бронирование."""
        return self.status == "cancelled"

    @property
    def is_completed(self):
        """Завершено ли бронирование."""
        return self.status == "completed"


class Notification(models.Model):
    """Модель уведомлений для пользователей."""

    NOTIFICATION_TYPES = [
        ("reservation_confirmation", "Подтверждение бронирования"),
        ("reservation_cancellation", "Отмена бронирования"),
        ("reminder", "Напоминание"),
        ("system", "Системное уведомление"),
    ]

    user = models.ForeignKey(
        User,
        verbose_name="Пользователь",
        help_text="Пользователь, которому адресовано уведомление",
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    reservation = models.ForeignKey(
        Reservation,
        verbose_name="Бронирование",
        help_text="Связанное бронирование",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    notification_type = models.CharField(
        verbose_name="Тип уведомления",
        help_text="Тип отправляемого уведомления",
        max_length=30,
        choices=NOTIFICATION_TYPES,
    )
    title = models.CharField(
        verbose_name="Заголовок",
        help_text="Краткий заголовок уведомления",
        max_length=200,
    )
    message = models.TextField(verbose_name="Сообщение", help_text="Текст уведомления")
    is_read = models.BooleanField(
        verbose_name="Прочитано",
        help_text="Прочитано ли уведомление пользователем",
        default=False,
    )
    created_at = models.DateTimeField(
        verbose_name="Дата создания",
        help_text="Дата и время создания уведомления",
        auto_now_add=True,
    )

    class Meta:
        verbose_name = "Уведомление"
        verbose_name_plural = "Уведомления"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
            models.Index(fields=["notification_type"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.user.username}"

    def mark_as_read(self):
        """Пометить уведомление как прочитанное."""
        self.is_read = True
        self.save()

    def mark_as_unread(self):
        """Пометить уведомление как непрочитанное."""
        self.is_read = False
        self.save()

    @property
    def is_reservation_related(self):
        """Связано ли уведомление с бронированием."""
        return self.reservation is not None

    def get_icon_class(self):
        """
        Возвращает класс иконки в зависимости от типа уведомления.
        """
        icons = {
            "reservation_confirmation": "bi-check-circle",
            "reservation_cancellation": "bi-x-circle",
            "reminder": "bi-bell",
            "system": "bi-info-circle",
        }
        return icons.get(self.notification_type, "bi-bell")

    def get_bootstrap_color(self):
        """
        Возвращает цвет Bootstrap в зависимости от типа уведомления.
        """
        colors = {
            "reservation_confirmation": "success",
            "reservation_cancellation": "danger",
            "reminder": "warning",
            "system": "info",
        }
        return colors.get(self.notification_type, "secondary")
