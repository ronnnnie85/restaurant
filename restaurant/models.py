from django.db import models
from django.utils.translation import gettext_lazy as _


class RestaurantInfo(models.Model):
    """Модель информации о ресторане."""

    name = models.CharField(
        verbose_name='Название ресторана',
        help_text='Укажите название ресторана',
        max_length=200
    )
    description = models.TextField(
        verbose_name='Краткое описание',
        help_text='Укажите краткое описание'
    )
    address = models.TextField(
        verbose_name='Адрес',
        help_text='Укажите адрес ресторана'
    )
    phone = models.CharField(
        verbose_name='Телефон',
        help_text='Укажите телефон',
        max_length=20
    )
    email = models.EmailField(
        verbose_name='Email',
        help_text='Укажите Email'
    )
    opening_hours = models.TextField(
        verbose_name='Часы работы',
        help_text='Укажите часы работы ресторана',
        default='12:00 - 23:00'
    )
    created_at = models.DateTimeField(
        verbose_name='Дата создания',
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        verbose_name='Дата обновления',
        auto_now=True
    )

    class Meta:
        verbose_name = 'Информация о ресторане'
        verbose_name_plural = 'Информация о ресторане'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        """
        Ограничиваем создание только одной записи.
        Если запись уже существует, обновляем ее.
        """
        if self.pk is None and RestaurantInfo.objects.exists():
            # Получаем существующую запись и обновляем ее
            existing = RestaurantInfo.objects.first()
            existing.name = self.name
            existing.description = self.description
            existing.address = self.address
            existing.phone = self.phone
            existing.email = self.email
            existing.opening_hours = self.opening_hours
            existing.save()
            return existing
        return super().save(*args, **kwargs)


class Table(models.Model):
    """Модель столика в ресторане."""

    TABLE_ZONE_CHOICES = [
        ('main', 'Основной зал'),
        ('terrace', 'Терраса'),
        ('vip', 'VIP зона'),
    ]

    number = models.CharField(
        verbose_name='Номер столика',
        help_text='Укажите номер столика',
        max_length=10,
        unique=True
    )
    capacity = models.PositiveIntegerField(
        verbose_name='Вместимость',
        help_text='Укажите вместимость столика'
    )
    zone = models.CharField(
        verbose_name='Зона',
        help_text='Укажите расположение столика в ресторане',
        max_length=20,
        choices=TABLE_ZONE_CHOICES
    )
    description = models.TextField(
        verbose_name='Описание',
        help_text='Укажите описание столика',
        blank=True,
        null=True
    )
    min_guests = models.PositiveIntegerField(
        verbose_name='Минимальное количество гостей',
        help_text='Укажите минимальное количество гостей для бронирования',
        default=1
    )
    max_guests = models.PositiveIntegerField(
        verbose_name='Максимальное количество гостей',
        help_text='Укажите максимальное количество гостей для бронирования',
        default=10
    )
    is_active = models.BooleanField(
        verbose_name='Активен',
        help_text='Укажите доступен ли столик для бронирования',
        default=True
    )
    created_at = models.DateTimeField(
        verbose_name='Дата создания',
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        verbose_name='Дата обновления',
        auto_now=True
    )

    class Meta:
        verbose_name = 'Столик'
        verbose_name_plural = 'Столики'
        ordering = ['zone', 'number']

    def __str__(self):
        return f'Столик {self.number} ({self.get_zone_display()}) - {self.capacity} мест'


class MenuCategory(models.Model):
    """Модель категории меню."""

    name = models.CharField(
        verbose_name='Название категории',
        help_text='Укажите название категории блюд',
        max_length=100
    )
    order = models.PositiveIntegerField(
        verbose_name='Порядок',
        help_text='Укажите порядок отображения категории',
        default=0
    )
    is_active = models.BooleanField(
        verbose_name='Активна',
        help_text='Укажите показывать ли категорию в меню',
        default=True
    )

    class Meta:
        verbose_name = 'Категория меню'
        verbose_name_plural = 'Категории меню'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    """Модель позиции меню."""

    name = models.CharField(
        verbose_name='Название блюда',
        help_text='Укажите название блюда или напитка',
        max_length=200
    )
    category = models.ForeignKey(
        MenuCategory,
        verbose_name='Категория',
        help_text='Укажите категорию к которой относится блюдо',
        on_delete=models.CASCADE,
        related_name='items'
    )
    description = models.TextField(
        verbose_name='Описание',
        help_text='Укажите описание блюда и его особенности',
        blank=True,
        null=True
    )
    price = models.DecimalField(
        verbose_name='Цена',
        help_text='Укажите стоимость блюда',
        max_digits=10,
        decimal_places=2
    )
    image = models.ImageField(
        verbose_name='Фотография блюда',
        help_text='Фотография блюда для отображения в меню',
        upload_to='menu_items/',
        blank=True,
        null=True
    )
    weight = models.CharField(
        verbose_name='Вес/Объем',
        help_text='Укажите вес или объем порции',
        max_length=50,
        blank=True,
        null=True
    )
    is_available = models.BooleanField(
        verbose_name='Доступно',
        help_text='Укажите доступно ли блюдо для заказа',
        default=True
    )
    order = models.PositiveIntegerField(
        verbose_name='Порядок',
        help_text='Укажите порядок отображения в категории',
        default=0
    )
    created_at = models.DateTimeField(
        verbose_name='Дата создания',
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        verbose_name='Дата обновления',
        auto_now=True
    )

    class Meta:
        verbose_name = 'Позиция меню'
        verbose_name_plural = 'Позиции меню'
        ordering = ['category__order', 'order', 'name']

    def __str__(self):
        return f'{self.name} - {self.price} руб.'

    def get_image_url(self):
        """Возвращает URL изображения или заглушку."""
        if self.image:
            return self.image.url
        return '/static/images/default_dish.jpg'