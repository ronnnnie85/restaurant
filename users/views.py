from django.shortcuts import redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import login, update_session_auth_hash
from django.contrib import messages
from django.views.generic import CreateView, UpdateView, TemplateView, FormView
from django.urls import reverse_lazy
from django.core.paginator import Paginator

from restaurant.models import RestaurantInfo
from .models import UserProfile, ContactMessage
from .forms import (
    CustomUserCreationForm,
    UserProfileForm,
    UserProfileExtraForm,
    ContactForm,
    PasswordChangeCustomForm,
)


class RegisterView(CreateView):
    """Форма регистрации нового пользователя"""

    form_class = CustomUserCreationForm
    template_name = "users/register.html"
    success_url = reverse_lazy("users:profile_view")

    def form_valid(self, form):
        """Обрабатывает успешную форму регистрации, вход пользователя и сообщение об успехе"""
        response = super().form_valid(form)
        user = form.instance
        login(self.request, user)
        messages.success(self.request, "Регистрация прошла успешно!")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class ProfileView(LoginRequiredMixin, UpdateView):
    """Просмотр и редактирование профиля пользователя"""

    model = UserProfile
    form_class = UserProfileExtraForm
    template_name = "users/profile.html"
    success_url = reverse_lazy("users:profile_view")

    def get_object(self):
        """Получение профиля пользователя, создание нового если не существует"""
        profile, created = UserProfile.objects.get_or_create(user=self.request.user)
        return profile

    def get_context_data(self, **kwargs):
        """Добавление формы пользователя в контекст"""
        context = super().get_context_data(**kwargs)
        context["user_form"] = UserProfileForm(instance=self.request.user)
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context

    def form_valid(self, form):
        """Обработка успешного обновления профиля пользователя"""
        user_form = UserProfileForm(
            self.request.POST, self.request.FILES, instance=self.request.user
        )
        if user_form.is_valid():
            user_form.save()
        messages.success(self.request, "Профиль успешно обновлен!")
        return super().form_valid(form)


class ChangePasswordView(LoginRequiredMixin, FormView):
    """Форма для изменения пароля пользователя"""

    template_name = "users/change_password.html"
    form_class = PasswordChangeCustomForm
    success_url = reverse_lazy("users:profile_view")

    def get_form_kwargs(self):
        """Добавление пользователя в параметры формы"""
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        """Обработка успешного изменения пароля"""
        user = form.save()
        update_session_auth_hash(self.request, user)
        messages.success(self.request, "Пароль успешно изменен!")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class ContactView(CreateView):
    """Форма для отправки контактного сообщения"""

    model = ContactMessage
    form_class = ContactForm
    template_name = "users/contact.html"
    success_url = reverse_lazy("users:contact")

    def form_valid(self, form):
        """Обработка успешной отправки контактного сообщения"""
        contact_message = form.save(commit=False)
        contact_message.ip_address = self.request.META.get("REMOTE_ADDR")
        contact_message.user_agent = self.request.META.get("HTTP_USER_AGENT")
        contact_message.save()
        messages.success(
            self.request,
            "Ваше сообщение успешно отправлено! Мы свяжемся с вами в ближайшее время.",
        )
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class UserReservationsView(LoginRequiredMixin, TemplateView):
    """Просмотр всех бронирований пользователя"""

    template_name = "reservations/my_reservations.html"

    def get_context_data(self, **kwargs):
        """Добавление списка бронирований в контекст"""
        context = super().get_context_data(**kwargs)
        user_reservations = self.request.user.reservations.all().order_by(
            "-reservation_datetime"
        )

        paginator = Paginator(user_reservations, 10)
        page_number = self.request.GET.get("page")
        page_obj = paginator.get_page(page_number)

        context["page_obj"] = page_obj
        context["reservations"] = page_obj.object_list
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class UserDashboardView(LoginRequiredMixin, TemplateView):
    """Панель управления пользователя с общей информацией"""

    template_name = "users/dashboard.html"

    def get_context_data(self, **kwargs):
        """Добавление информации о пользователе в контекст"""
        context = super().get_context_data(**kwargs)
        user = self.request.user

        context.update(
            {
                "user": user,
                "recent_reservations": user.reservations.all().order_by("-created_at")[
                    :5
                ],
                "upcoming_reservations": user.reservations.filter(
                    status__in=["pending", "confirmed"]
                ).order_by("reservation_datetime")[:5],
                "total_reservations": user.reservations.count(),
                "confirmed_reservations": user.reservations.filter(
                    status="confirmed"
                ).count(),
            }
        )
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context


class ProfileUpdateView(LoginRequiredMixin, TemplateView):
    """Форма для отображения и редактирования профиля и дополнительной информации"""

    template_name = "users/profile_update.html"

    def get_context_data(self, **kwargs):
        """Добавление форм профиля и дополнительной информации в контекст"""
        context = super().get_context_data(**kwargs)
        user = self.request.user
        profile, created = UserProfile.objects.get_or_create(user=user)

        context.update(
            {
                "user_form": UserProfileForm(instance=user),
                "profile_form": UserProfileExtraForm(instance=profile),
            }
        )
        context['restaurant_info'] = RestaurantInfo.objects.first()
        return context

    def post(self, request, *args, **kwargs):
        """Обработка отправки формы обновления профиля"""
        user = self.request.user
        profile, created = UserProfile.objects.get_or_create(user=user)

        user_form = UserProfileForm(request.POST, request.FILES, instance=user)
        profile_form = UserProfileExtraForm(request.POST, instance=profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Профиль успешно обновлен!")
            return redirect("users:profile_view")

        context = self.get_context_data(user_form=user_form, profile_form=profile_form)
        return self.render_to_response(context)
