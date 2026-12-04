from django.shortcuts import get_object_or_404
from django.views.generic import DetailView, ListView, TemplateView

from .models import Driver, Race
from .queries import (
    all_seasons,
    driver_age,
    driver_stats,
    drivers_for_list,
    latest_season_with_results,
    neighbouring_races,
    race_result_rows,
    race_start,
    recent_results,
    season_calendar,
    seasons_with_results,
)
from .standings import (
    FALLBACK_COLOR,
    constructor_standings,
    driver_career,
    driver_standings,
)


class SeasonMixin:
    """Adds `seasons` and `season` to the context, reading ?season= from the URL."""

    def get_seasons(self):
        raise NotImplementedError

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        seasons = self.get_seasons()
        try:
            season = int(self.request.GET.get("season", ""))
        except ValueError:
            season = None
        if season not in seasons:
            season = seasons[0] if seasons else None
        context["seasons"] = seasons
        context["season"] = season
        return context


class StandingsView(SeasonMixin, TemplateView):
    template_name = "racing/standings.html"

    def get_seasons(self):
        return seasons_with_results()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        kind = self.request.GET.get("type")
        if kind not in ("drivers", "constructors"):
            kind = "drivers"

        season = context["season"]
        rows, rounds_done = [], 0
        if season:
            rows = driver_standings(season) if kind == "drivers" else constructor_standings(season)
            rounds_done = (
                Race.objects.filter(season=season, results__isnull=False).distinct().count()
            )

        context.update(kind=kind, rows=rows, rounds_done=rounds_done)
        return context


class RaceListView(SeasonMixin, TemplateView):
    template_name = "racing/race_list.html"

    def get_seasons(self):
        return all_seasons()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        season = context["season"]

        races, next_race = [], None
        if season:
            races, next_race = season_calendar(season)

        context.update(
            races=races,
            next_race=next_race,
            next_start_iso=race_start(next_race).isoformat() if next_race else "",
        )
        return context


class RaceDetailView(DetailView):
    template_name = "racing/race_detail.html"
    context_object_name = "race"

    def get_object(self, queryset=None):
        return get_object_or_404(
            Race.objects.select_related("circuit"),
            season=self.kwargs["season"],
            slug=self.kwargs["slug"],
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        race = self.object
        results = race_result_rows(race)
        previous_race, next_race = neighbouring_races(race)
        context.update(
            results=results,
            podium=results[:3],
            sessions=race.sessions.all(),
            previous_race=previous_race,
            next_race=next_race,
        )
        return context


class DriverListView(ListView):
    template_name = "racing/driver_list.html"
    context_object_name = "drivers"

    def get_show(self):
        return "all" if self.request.GET.get("show") == "all" else "current"

    def get_queryset(self):
        return drivers_for_list(self.get_show())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        drivers = list(context["drivers"])
        for driver in drivers:
            driver.color = driver.team.color if driver.team else FALLBACK_COLOR
        context.update(
            drivers=drivers,
            show=self.get_show(),
            latest_season=latest_season_with_results(),
        )
        return context


class DriverDetailView(DetailView):
    template_name = "racing/driver_detail.html"
    context_object_name = "driver"
    queryset = Driver.objects.select_related("team")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        driver = self.object
        career = driver_career(driver)
        context.update(
            color=driver.team.color if driver.team else FALLBACK_COLOR,
            age=driver_age(driver),
            career=career,
            stats=driver_stats(driver, career),
            recent=recent_results(driver),
            first_season=career[-1]["season"] if career else None,
            last_season=career[0]["season"] if career else None,
        )
        return context