from django.urls import path

from . import views

app_name = "racing"

urlpatterns = [
    path("standings/", views.standings, name="standings"),
    path("races/", views.race_list, name="race_list"),
    path("races/<int:season>/<slug:slug>/", views.race_detail, name="race_detail"),
    path("drivers/", views.driver_list, name="driver_list"),
    path("drivers/<slug:slug>/", views.driver_detail, name="driver_detail"),
]