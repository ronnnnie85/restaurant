from django.urls import path
from . import views
from .apps import ReservationsConfig

app_name = ReservationsConfig.name

urlpatterns = [
    path("create/", views.CreateReservationView.as_view(), name="create"),
    path(
        "check-availability/",
        views.CheckAvailabilityView.as_view(),
        name="check_availability",
    ),
    path("my/", views.MyReservationsView.as_view(), name="my_reservations"),
    path("<int:pk>/", views.ReservationDetailView.as_view(), name="detail"),
    path("<int:pk>/cancel/", views.CancelReservationView.as_view(), name="cancel"),
    path("calendar/", views.ReservationCalendarView.as_view(), name="calendar"),
    path("notifications/", views.NotificationsView.as_view(), name="notifications"),
]
