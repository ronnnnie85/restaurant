from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import Reservation, Table


class ReservationForm(forms.ModelForm):
    """Форма создания бронирования."""

    reservation_date = forms.DateField(
        label="Дата бронирования",
        help_text="Выберите дату бронирования",
        widget=forms.DateInput(
            attrs={
                "type": "date",
                "class": "form-control",
                "min": timezone.now().date().isoformat(),
            }
        ),
    )

    reservation_time = forms.TimeField(
        label="Время бронирования",
        help_text="Выберите время бронирования",
        widget=forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
    )

    table = forms.ModelChoiceField(
        label="Столик",
        help_text="Выберите столик",
        queryset=Table.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": "form-control"}),
        empty_label="Выберите столик",
    )

    class Meta:
        model = Reservation
        # В модель сохраняются только эти поля,
        # table и reservation_datetime задаём вручную в save()
        fields = ("guests", "special_requests")
        widgets = {
            "guests": forms.NumberInput(
                attrs={"class": "form-control", "min": 1, "max": 20}
            ),
            "special_requests": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Особые пожелания.",
                }
            ),
        }
        labels = {
            "guests": "Количество гостей",
            "special_requests": "Особые пожелания",
        }
        help_texts = {
            "guests": "Количество человек для бронирования",
            "special_requests": "Дополнительные пожелания",
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        self.table_id = kwargs.pop("table_id", None)
        self.reservation_date = kwargs.pop("reservation_date", None)
        self.reservation_time = kwargs.pop("reservation_time", None)
        super().__init__(*args, **kwargs)

        # Если пришли параметры из availability — подставляем столик и скрываем select
        if self.table_id and self.reservation_date and self.reservation_time:
            try:
                table = Table.objects.get(id=self.table_id, is_active=True)
                self.fields["table"].initial = table
                self.fields["table"].widget = forms.HiddenInput()
            except Table.DoesNotExist:
                pass

    def clean(self):
        """Валидация всей формы."""
        cleaned_data = super().clean()
        reservation_date = cleaned_data.get("reservation_date")
        reservation_time = cleaned_data.get("reservation_time")
        table = cleaned_data.get("table")
        guests = cleaned_data.get("guests")

        if reservation_date and reservation_time and table:
            reservation_datetime = timezone.make_aware(
                timezone.datetime.combine(reservation_date, reservation_time)
            )

            # Дата/время должны быть в будущем
            if reservation_datetime <= timezone.now():
                raise ValidationError("Дата бронирования должна быть в будущем!")

            # Часы работы ресторана
            hour = reservation_datetime.hour
            if hour < 12 or hour >= 23:
                raise ValidationError("Ресторан работает с 12:00 до 23:00")

            # Проверка вместимости столика
            if guests:
                if guests < table.min_guests:
                    raise ValidationError(
                        f"Минимальное количество гостей: {table.min_guests}"
                    )
                if guests > table.max_guests:
                    raise ValidationError(
                        f"Максимальное количество гостей: {table.max_guests}"
                    )

            # Проверка на конфликтующие бронирования
            conflicting_reservations = Reservation.objects.filter(
                table=table,
                reservation_datetime=reservation_datetime,
                status__in=["pending", "confirmed"],
            ).exists()

            if conflicting_reservations:
                raise ValidationError("Этот стол уже забронирован на выбранное время!")

            # Сохраняем рассчитанное значение для использования в save()
            cleaned_data["reservation_datetime"] = reservation_datetime

        return cleaned_data

    def save(self, commit=True):
        """Сохранение бронирования."""
        reservation = super().save(commit=False)

        # Привязываем пользователя
        if self.user:
            reservation.user = self.user

        # ВАЖНО: сохраняем столик из формы
        reservation.table = self.cleaned_data["table"]

        # И дату/время из рассчитанного поля
        reservation.reservation_datetime = self.cleaned_data["reservation_datetime"]

        if commit:
            reservation.save()
        return reservation


class ReservationCancelForm(forms.Form):
    """Форма отмены бронирования."""

    reason = forms.CharField(
        label="Причина отмены",
        help_text="Необязательная причина отмены",
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Причина отмены (необязательно)",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        self.reservation = kwargs.pop("reservation", None)
        super().__init__(*args, **kwargs)

    def clean(self):
        """Валидация возможности отмены."""
        cleaned_data = super().clean()
        if self.reservation and not self.reservation.can_be_cancelled():
            raise ValidationError("Это бронирование нельзя отменить")
        return cleaned_data
