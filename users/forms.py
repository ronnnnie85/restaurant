from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.auth import password_validation
from .models import User, UserProfile, ContactMessage


class CustomUserCreationForm(UserCreationForm):
    """Форма для создания пользователя с кастомными полями"""

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "Email"}
        ),
    )
    phone = forms.CharField(
        required=False,
        max_length=20,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Телефон"}
        ),
    )

    class Meta:
        model = User
        fields = ("username", "email", "phone", "password1", "password2")
        widgets = {
            "username": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Имя пользователя"}
            ),
        }

    def __init__(self, *args, **kwargs):
        """Инициализация формы с кастомными виджетами для паролей"""
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget = forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Пароль"}
        )
        self.fields["password2"].widget = forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Подтверждение пароля"}
        )

    def save(self, commit=True):
        """Сохраняет пользователя и создает профиль пользователя"""
        user = super().save(commit=False)
        if commit:
            user.save()
            # Создаем профиль пользователя
            UserProfile.objects.create(user=user)
        return user


class CustomUserChangeForm(UserChangeForm):
    """Форма для изменения информации о пользователе"""

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "phone",
            "first_name",
            "last_name",
            "birth_date",
            "preferences",
            "avatar",
        )


class UserProfileForm(forms.ModelForm):
    """Форма для редактирования профиля пользователя"""

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
            "phone",
            "birth_date",
            "preferences",
            "avatar",
        )
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "birth_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "preferences": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Диетические предпочтения, аллергии и т.д.",
                }
            ),
            "avatar": forms.FileInput(attrs={"class": "form-control"}),
        }


class UserProfileExtraForm(forms.ModelForm):
    """Форма для дополнительной информации о пользователе"""

    class Meta:
        model = UserProfile
        fields = (
            "address",
            "city",
            "newsletter_subscription",
            "sms_notifications",
        )
        widgets = {
            "address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Ваш адрес",
                }
            ),
            "city": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Город",
                }
            ),
            "newsletter_subscription": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "sms_notifications": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }


class ContactForm(forms.ModelForm):
    """Форма для отправки контактного сообщения"""

    class Meta:
        model = ContactMessage
        fields = ("name", "email", "phone", "subject", "message")
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ваше имя"}
            ),
            "email": forms.EmailInput(
                attrs={"class": "form-control", "placeholder": "Ваш email"}
            ),
            "phone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ваш телефон"}
            ),
            "subject": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Тема сообщения"}
            ),
            "message": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ваше сообщение",
                    "rows": 5,
                }
            ),
        }


class PasswordChangeCustomForm(forms.Form):
    """Форма для изменения пароля пользователя"""

    old_password = forms.CharField(
        label="Старый пароль",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        strip=False,
    )
    new_password1 = forms.CharField(
        label="Новый пароль",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        strip=False,
        help_text=password_validation.password_validators_help_text_html(),
    )
    new_password2 = forms.CharField(
        label="Подтверждение нового пароля",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        strip=False,
    )

    def __init__(self, user, *args, **kwargs):
        """Инициализация формы с доступом к текущему пользователю"""
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        """Проверка старого пароля на корректность"""
        old_password = self.cleaned_data.get("old_password")
        if not self.user.check_password(old_password):
            raise forms.ValidationError("Старый пароль введен неверно.")
        return old_password

    def clean(self):
        """Проверка совпадения новых паролей"""
        cleaned_data = super().clean()
        password1 = cleaned_data.get("new_password1")
        password2 = cleaned_data.get("new_password2")

        if password1 and password2 and password1 != password2:
            self.add_error("new_password2", "Пароли не совпадают.")

        return cleaned_data

    def save(self, commit=True):
        """Сохраняет новый пароль для пользователя"""
        password = self.cleaned_data["new_password1"]
        self.user.set_password(password)
        if commit:
            self.user.save()
        return self.user
