from django import forms
from django.utils import timezone
from .models import Table


class TableSearchForm(forms.Form):
    """Форма поиска доступных столиков."""

    date = forms.DateField(
        label='Дата',
        help_text='Выберите дату посещения',
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'min': timezone.now().date().isoformat()
        })
    )
    time = forms.TimeField(
        label='Время',
        help_text='Выберите время посещения',
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control'
        })
    )
    guests = forms.IntegerField(
        label='Количество гостей',
        help_text='Количество человек',
        min_value=1,
        max_value=20,
        initial=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'max': 20
        })
    )

    def clean_date(self):
        """Валидация даты."""
        date = self.cleaned_data.get('date')
        if date and date < timezone.now().date():
            raise forms.ValidationError('Дата не может быть в прошлом.')
        return date