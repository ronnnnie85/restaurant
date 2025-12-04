from django import forms
from django.utils import timezone
from datetime import timedelta, datetime
from .models import Table


class TableSearchForm(forms.Form):
    """Форма поиска доступных столиков."""

    date = forms.DateField(
        label="Дата",
        help_text="Выберите дату посещения",
        widget=forms.DateInput(
            attrs={
                "type": "date",
                "class": "form-control",
                "min": timezone.now().date().isoformat(),
                "max": (timezone.now().date() + timedelta(days=365)).isoformat(),
            }
        ),
    )
    time = forms.TimeField(
        label="Время",
        help_text="Выберите время посещения",
        widget=forms.TimeInput(
            attrs={
                "type": "time",
                "class": "form-control",
                "min": "12:00",
                "max": "22:00",
            }
        ),
    )
    guests = forms.IntegerField(
        label="Количество гостей",
        help_text="Количество человек",
        min_value=1,
        max_value=20,
        initial=2,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 20}),
    )

    def clean_date(self):
        """Валидация даты."""
        date = self.cleaned_data.get("date")
        if date:
            if date < timezone.now().date():
                raise forms.ValidationError("Дата не может быть в прошлом.")
            if date > timezone.now().date() + timedelta(days=365):
                raise forms.ValidationError(
                    "Бронирование возможно не более чем на год вперед."
                )
        return date

    def clean_time(self):
        """Валидация времени."""
        time = self.cleaned_data.get("time")
        if time:
            if time < datetime.strptime("12:00", "%H:%M").time():
                raise forms.ValidationError("Ресторан открывается в 12:00.")
            if time > datetime.strptime("22:00", "%H:%M").time():
                raise forms.ValidationError("Последнее бронирование в 22:00.")
        return time

    def clean(self):
        """Общая валидация формы."""
        cleaned_data = super().clean()
        date = cleaned_data.get("date")
        time = cleaned_data.get("time")

        if date and time:
            reservation_datetime = timezone.make_aware(datetime.combine(date, time))
            if reservation_datetime <= timezone.now():
                raise forms.ValidationError("Время бронирования должно быть в будущем.")

        return cleaned_data
