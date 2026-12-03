from django.contrib import admin
from django import forms
from django.db import models
from .models import Team, Driver, Circuit, Race, RaceSession, RaceResult, SyncLog


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "nationality", "color", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ("full_name", "code", "number", "team", "nationality", "is_active")
    list_filter = ("is_active", "team", "nationality")
    search_fields = ("first_name", "last_name", "code")
    prepopulated_fields = {"slug": ("first_name", "last_name")}


@admin.register(Circuit)
class CircuitAdmin(admin.ModelAdmin):
    list_display = ("name", "locality", "country", "length_km", "turns_count")
    list_filter = ("country",)
    search_fields = ("name", "locality", "country")
    prepopulated_fields = {"slug": ("name",)}


class RaceSessionInline(admin.TabularInline):
    model = RaceSession
    extra = 0


class RaceResultInline(admin.TabularInline):
    model = RaceResult
    extra = 0
    autocomplete_fields = ("driver", "team")
    fields = ("driver", "team", "grid", "position", "position_text", "points", "laps", "fastest_lap", "status")
    formfield_overrides = {
        models.PositiveSmallIntegerField: {"widget": forms.NumberInput(attrs={"style": "width: 4.5em;"})},
        models.DecimalField: {"widget": forms.NumberInput(attrs={"style": "width: 5em;"})},
        models.CharField: {"widget": forms.TextInput(attrs={"style": "width: 4em;"})},
    }


@admin.register(Race)
class RaceAdmin(admin.ModelAdmin):
    list_display = ("name", "season", "round", "circuit", "date")
    list_filter = ("season", "circuit__country")
    search_fields = ("name", "circuit__name")
    date_hierarchy = "date"
    prepopulated_fields = {"slug": ("name",)}
    inlines = [RaceSessionInline, RaceResultInline]


@admin.register(RaceResult)
class RaceResultAdmin(admin.ModelAdmin):
    list_display = ("race", "driver", "team", "grid", "position", "points", "status")
    list_filter = ("race__season", "team")
    search_fields = ("driver__first_name", "driver__last_name", "race__name")
    autocomplete_fields = ("race", "driver", "team")
    
@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = ("started_at", "sync_type", "status", "items_updated")
    list_filter = ("status",)
    readonly_fields = ("sync_type", "status", "items_updated", "summary", "started_at", "finished_at")