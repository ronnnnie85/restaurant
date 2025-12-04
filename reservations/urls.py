from django.urls import path

from . import views
from .apps import ReservationsConfig

app_name = ReservationsConfig.name

urlpatterns = [
    path('create/', views.CreateReservationView.as_view(), name='create'),
    path('my/', views.MyReservationsView.as_view(), name='my_reservations'),
    path('<int:pk>/', views.reservation_detail, name='detail'),
    path('<int:pk>/cancel/', views.cancel_reservation, name='cancel'),
    path('calendar/', views.ReservationCalendarView.as_view(), name='calendar'),
    path('api/check-availability/', views.check_table_availability, name='check_availability'),
]