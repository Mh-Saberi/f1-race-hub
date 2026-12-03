from django.shortcuts import render
from .models import Race, RaceResult, RaceSession
from .standings import constructor_standings, driver_standings
from datetime import datetime, time, timezone as dt_timezone
from django.db.models import Prefetch
from django.utils import timezone


def standings(request):
    seasons = list(
        Race.objects.filter(results__isnull=False)
        .values_list("season", flat=True)
        .distinct()
        .order_by("-season")
    )

    kind = request.GET.get("type")
    if kind not in ("drivers", "constructors"):
        kind = "drivers"

    try:
        season = int(request.GET.get("season", ""))
    except ValueError:
        season = None
    if season not in seasons:
        season = seasons[0] if seasons else None

    rows, rounds_done = [], 0
    if season:
        rows = driver_standings(season) if kind == "drivers" else constructor_standings(season)
        rounds_done = (
            Race.objects.filter(season=season, results__isnull=False).distinct().count()
        )

    return render(
        request,
        "racing/standings.html",
        {
            "seasons": seasons,
            "season": season,
            "kind": kind,
            "rows": rows,
            "rounds_done": rounds_done,
        },
    )
    
def _pick_season(request, seasons):
    try:
        season = int(request.GET.get("season", ""))
    except ValueError:
        season = None
    if season not in seasons:
        return seasons[0] if seasons else None
    return season


def race_list(request):
    seasons = list(
        Race.objects.values_list("season", flat=True).distinct().order_by("-season")
    )
    season = _pick_season(request, seasons)

    races, next_race, next_start_iso = [], None, ""
    if season:
        races = list(
            Race.objects.filter(season=season)
            .select_related("circuit")
            .prefetch_related(
                Prefetch(
                    "results",
                    queryset=RaceResult.objects.filter(position=1).select_related("driver", "team"),
                    to_attr="winner_results",
                ),
                Prefetch(
                    "sessions",
                    queryset=RaceSession.objects.filter(session_type=RaceSession.SessionType.RACE),
                    to_attr="race_sessions",
                ),
            )
            .order_by("round")
        )
        for race in races:
            race.winner = race.winner_results[0] if race.winner_results else None
            race.start = race.race_sessions[0].start_time if race.race_sessions else None

        today = timezone.localdate()
        upcoming = [r for r in races if r.winner is None and r.date >= today]
        if upcoming:
            next_race = upcoming[0]
            start = next_race.start or datetime.combine(
                next_race.date, time.min, tzinfo=dt_timezone.utc
            )
            next_start_iso = start.isoformat()

    return render(
        request,
        "racing/race_list.html",
        {
            "seasons": seasons,
            "season": season,
            "races": races,
            "next_race": next_race,
            "next_start_iso": next_start_iso,
        },
    )