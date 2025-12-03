from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .apps import UsersConfig

app_name = UsersConfig.name

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="users/login.html", redirect_authenticated_user=True
        ),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(template_name="users/logout.html"),
        name="logout",
    ),
    path("register/", views.RegisterView.as_view(), name="register"),
    path("profile/", views.profile_update, name="profile"),
    path("profile/view/", views.ProfileView.as_view(), name="profile_view"),
    path("profile/password/", views.change_password, name="change_password"),
    path("reservations/", views.UserReservationsView.as_view(), name="my_reservations"),
    path("dashboard/", views.user_dashboard, name="dashboard"),
    path("contact/", views.ContactView.as_view(), name="contact"),
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(template_name="users/password_reset.html"),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="users/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset-confirm/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="users/password_reset_confirm.html"
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset-complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="users/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
]
