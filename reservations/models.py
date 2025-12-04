from django.db import models
from users.models import User
from restaurant.models import Table


class Reservation(models.Model):
    """Модель бронирования столика."""

    STATUS_CHOICES = [
        ('pending', 'Ожидание подтверждения'),
        ('confirmed', 'Подтверждено'),
        ('cancelled', 'Отменено'),
        ('completed', 'Завершено'),
    ]

    user = models.ForeignKey(
        User,
        verbose_name='Пользователь',
        help_text='Пользователь, создавший бронирование',
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    table = models.ForeignKey(
        Table,
        verbose_name='Столик',
        help_text='Забронированный столик',
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    reservation_datetime = models.DateTimeField(
        verbose_name='Дата и время бронирования',
        help_text='Дата и время, на которые забронирован столик'
    )
    guests = models.PositiveIntegerField(
        verbose_name='Количество гостей',
        help_text='Количество человек для бронирования'
    )
    special_requests = models.TextField(
        verbose_name='Особые пожелания',
        help_text='Дополнительные пожелания по бронированию',
        blank=True,
        null=True
    )
    status = models.CharField(
        verbose_name='Статус',
        help_text='Текущий статус бронирования',
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    created_at = models.DateTimeField(
        verbose_name='Дата создания',
        help_text='Дата и время создания бронирования',
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        verbose_name='Дата обновления',
        help_text='Дата и время последнего обновления',
        auto_now=True
    )

    class Meta:
        verbose_name = 'Бронирование'
        verbose_name_plural = 'Бронирования'
        ordering = ['-reservation_datetime']
        indexes = [
            models.Index(fields=['reservation_datetime', 'status']),
            models.Index(fields=['user', 'status']),
        ]

    def __str__(self):
        return f'Бронирование #{self.id} - {self.user.username} - {self.reservation_datetime}'

    def can_be_cancelled(self):
        """Проверяет, можно ли отменить бронирование."""
        from django.utils import timezone
        if self.status != 'pending' and self.status != 'confirmed':
            return False
        time_difference = self.reservation_datetime - timezone.now()
        return time_difference.total_seconds() > 7200  # 2 часа в секундах


class Notification(models.Model):
    """Модель уведомлений для пользователей."""

    NOTIFICATION_TYPES = [
        ('reservation_confirmation', 'Подтверждение бронирования'),
        ('reservation_cancellation', 'Отмена бронирования'),
        ('reminder', 'Напоминание'),
    ]

    user = models.ForeignKey(
        User,
        verbose_name='Пользователь',
        help_text='Пользователь, которому адресовано уведомление',
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    reservation = models.ForeignKey(
        Reservation,
        verbose_name='Бронирование',
        help_text='Связанное бронирование',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    notification_type = models.CharField(
        verbose_name='Тип уведомления',
        help_text='Тип отправляемого уведомления',
        max_length=30,
        choices=NOTIFICATION_TYPES
    )
    title = models.CharField(
        verbose_name='Заголовок',
        help_text='Краткий заголовок уведомления',
        max_length=200
    )
    message = models.TextField(
        verbose_name='Сообщение',
        help_text='Текст уведомления'
    )
    is_read = models.BooleanField(
        verbose_name='Прочитано',
        help_text='Прочитано ли уведомление пользователем',
        default=False
    )
    created_at = models.DateTimeField(
        verbose_name='Дата создания',
        help_text='Дата и время создания уведомления',
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'Уведомление'
        verbose_name_plural = 'Уведомления'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
        ]

    def __str__(self):
        return f'{self.title} - {self.user.username}'