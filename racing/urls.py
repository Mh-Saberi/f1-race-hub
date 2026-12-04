from django.urls import path

from . import views

app_name = "racing"

urlpatterns = [
    path("standings/", views.StandingsView.as_view(), name="standings"),
    path("races/", views.RaceListView.as_view(), name="race_list"),
    path("races/<int:season>/<slug:slug>/", views.RaceDetailView.as_view(), name="race_detail"),
    path("drivers/", views.DriverListView.as_view(), name="driver_list"),
    path("drivers/<slug:slug>/", views.DriverDetailView.as_view(), name="driver_detail"),
]