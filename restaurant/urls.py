from django.urls import path

from . import views
from .apps import RestaurantConfig

app_name = RestaurantConfig.name

app_name = "restaurant"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("tables/", views.TablesView.as_view(), name="tables"),
    path("availability/", views.TableAvailabilityView.as_view(), name="availability"),
    path("menu/", views.MenuView.as_view(), name="menu"),
    path('about/', views.AboutPageView.as_view(), name='about'),
]
