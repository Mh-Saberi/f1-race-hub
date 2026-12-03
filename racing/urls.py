from django.urls import path

from . import views

app_name = "racing"

urlpatterns = [
    path("standings/", views.standings, name="standings"),
    path("races/", views.race_list, name="race_list"),
]