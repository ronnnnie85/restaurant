from django.contrib.auth.models import BaseUserManager, AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    """Кастомный менеджер для модели User"""

    def create_user(self, email, username, password=None, **extra_fields):
        """Создает и сохраняет пользователя с email, username и паролем."""
        if not email:
            raise ValueError(_("Email обязателен для заполнения"))
        if not username:
            raise ValueError(_("Имя пользователя обязательно для заполнения"))

        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        """Создает и сохраняет суперпользователя."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", "admin")
        extra_fields.setdefault("email_verified", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Суперпользователь должен иметь is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Суперпользователь должен иметь is_superuser=True."))

        return self.create_user(email, username, password, **extra_fields)

    def customers(self):
        """Возвращает всех клиентов"""
        return self.filter(role="customer")

    def staff_members(self):
        """Возвращает всех сотрудников (staff + admin)"""
        return self.filter(role__in=["staff", "admin"])

    def admins(self):
        """Возвращает всех администраторов"""
        return self.filter(role="admin")

    def with_verified_email(self):
        """Возвращает пользователей с подтвержденным email"""
        return self.filter(email_verified=True)

    def get_by_email(self, email):
        """Получить пользователя по email (регистронезависимо)"""
        return self.get(email__iexact=email)

    def search(self, query):
        """Поиск пользователей по email, username, имени или фамилии"""
        return self.filter(
            models.Q(email__icontains=query)
            | models.Q(username__icontains=query)
            | models.Q(first_name__icontains=query)
            | models.Q(last_name__icontains=query)
        )


class ContactMessageManager(models.Manager):
    """Кастомный менеджер для ContactMessage"""

    def unread(self):
        """Непрочитанные сообщения"""
        return self.filter(is_read=False)

    def read(self):
        """Прочитанные сообщения"""
        return self.filter(is_read=True)

    def responded(self):
        """Сообщения с ответами"""
        return self.filter(is_responded=True)

    def pending_response(self):
        """Сообщения, требующие ответа"""
        return self.filter(is_read=True, is_responded=False)

    def recent(self, days=7):
        """Сообщения за последние N дней"""
        from django.utils import timezone
        from datetime import timedelta

        cutoff_date = timezone.now() - timedelta(days=days)
        return self.filter(created_at__gte=cutoff_date)

    def search(self, query):
        """Поиск сообщений по различным полям"""
        return self.filter(
            models.Q(name__icontains=query)
            | models.Q(email__icontains=query)
            | models.Q(subject__icontains=query)
            | models.Q(message__icontains=query)
        )


class User(AbstractUser):
    """Модель пользователя с кастомными полями и методами"""

    ROLE_CHOICES = [
        ("customer", _("Клиент")),
        ("staff", _("Персонал")),
        ("admin", _("Администратор")),
    ]

    email = models.EmailField(
        unique=True,
        blank=False,
        verbose_name="Email",
        help_text="Укажите Email",
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Телефон",
        help_text="Укажите телефон",
    )
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="customer",
        verbose_name="Роль",
        help_text="Укажите роль",
    )
    preferences = models.TextField(
        blank=True,
        null=True,
        verbose_name="Предпочтения",
        help_text="Укажите предпочтения",
    )
    birth_date = models.DateField(
        blank=True,
        null=True,
        verbose_name="Дата рождения",
        help_text="Укажите дату рождения",
    )
    avatar = models.ImageField(
        upload_to="avatars/",
        blank=True,
        null=True,
        verbose_name="Аватар",
        help_text="Укажите аватар",
    )
    email_verified = models.BooleanField(
        default=False,
        verbose_name="Email подтвержден",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата регистрации",
        help_text="Укажите дату регистрации",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Дата изменения",
        help_text="Укажите дату изменения",
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        verbose_name = _("Пользователь")
        verbose_name_plural = _("Пользователи")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["role"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        """Строковое представление пользователя"""
        return f"{self.username} ({self.get_role_display()})"

    @property
    def is_staff_member(self):
        """Проверка, является ли пользователь сотрудником"""
        return self.role in ["staff", "admin"]

    @property
    def is_customer(self):
        """Проверка, является ли пользователь клиентом"""
        return self.role == "customer"

    def get_full_name_or_username(self):
        """Возвращает полное имя или username, если имя не указано"""
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name if full_name else self.username

    def create_profile(self):
        """Создает профиль пользователя при необходимости"""
        if not hasattr(self, "profile"):
            UserProfile.objects.create(user=self)
        return self.profile


class UserProfile(models.Model):
    """Профиль пользователя, содержащий дополнительную информацию"""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="Пользователь",
        help_text="Укажите пользователя",
    )
    address = models.TextField(
        blank=True,
        null=True,
        verbose_name="Адрес",
        help_text="Укажите адрес",
    )
    city = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Город",
        help_text="Укажите город",
    )
    newsletter_subscription = models.BooleanField(
        default=True,
        verbose_name="Подписка на рассылку",
    )
    sms_notifications = models.BooleanField(
        default=True,
        verbose_name="SMS уведомления",
    )

    class Meta:
        verbose_name = _("Профиль пользователя")
        verbose_name_plural = _("Профили пользователей")

    def __str__(self):
        """Строковое представление профиля пользователя"""
        return f"Профиль {self.user.username}"


class ContactMessage(models.Model):
    """Модель контактного сообщения от пользователя"""

    name = models.CharField(
        max_length=100,
        verbose_name="Имя",
    )
    email = models.EmailField(
        verbose_name="Email",
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Телефон",
    )
    subject = models.CharField(
        max_length=200,
        verbose_name="Тема",
    )
    message = models.TextField(
        verbose_name="Сообщение",
    )
    ip_address = models.GenericIPAddressField(
        blank=True,
        null=True,
        verbose_name="IP адрес",
    )
    user_agent = models.TextField(
        blank=True,
        null=True,
        verbose_name="User Agent",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )
    is_read = models.BooleanField(
        default=False,
        verbose_name="Прочитано",
    )
    is_responded = models.BooleanField(
        default=False,
        verbose_name="Отвечено",
    )

    objects = ContactMessageManager()

    class Meta:
        verbose_name = _("Контактное сообщение")
        verbose_name_plural = _("Контактные сообщения")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_read"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["email"]),
        ]

    def __str__(self):
        """Строковое представление контактного сообщения"""
        return f"{self.name}: {self.subject}"

    def mark_as_read(self):
        """Пометить сообщение как прочитанное"""
        self.is_read = True
        self.save(update_fields=["is_read"])

    def mark_as_responded(self):
        """Пометить сообщение как отвеченное"""
        self.is_responded = True
        self.save(update_fields=["is_responded"])

    @property
    def short_message(self):
        """Краткая версия сообщения (первые 100 символов)"""
        if len(self.message) > 100:
            return self.message[:100] + "..."
        return self.message
