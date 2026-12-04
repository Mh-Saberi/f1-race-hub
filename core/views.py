from django.views.generic import TemplateView

from racing.models import Team
from racing.queries import get_latest_race, get_next_race, race_result_rows, race_start
from racing.standings import constructor_standings, driver_standings


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        next_race = get_next_race()
        latest_race = get_latest_race()

        context["hero_race"] = next_race or latest_race
        context["hero_is_next"] = next_race is not None
        if next_race:
            context["next_start_iso"] = race_start(next_race).isoformat()

        context["latest_race"] = latest_race
        if latest_race:
            context["podium"] = race_result_rows(latest_race)[:3]
            context["standings_season"] = latest_race.season
            context["driver_rows"] = driver_standings(latest_race.season)[:5]
            context["constructor_rows"] = constructor_standings(latest_race.season)[:3]

        context["teams"] = Team.objects.filter(is_active=True)
        return context