from datetime import datetime, time, timezone as dt_timezone

from django.db.models import Max, Prefetch
from django.utils import timezone

from .models import Driver, Race, RaceResult, RaceSession
from .standings import FALLBACK_COLOR, text_on


# Races

def race_start(race):
    """Start of the race session, or midnight UTC of the race date as a fallback."""
    session = race.sessions.filter(session_type=RaceSession.SessionType.RACE).first()
    if session and session.start_time:
        return session.start_time
    return datetime.combine(race.date, time.min, tzinfo=dt_timezone.utc)


def get_next_race():
    return (
        Race.objects.filter(date__gte=timezone.localdate(), results__isnull=True)
        .select_related("circuit")
        .order_by("date")
        .first()
    )


def get_latest_race():
    return (
        Race.objects.filter(results__isnull=False)
        .select_related("circuit")
        .order_by("-date")
        .first()
    )


def seasons_with_results():
    return list(
        Race.objects.filter(results__isnull=False)
        .values_list("season", flat=True)
        .distinct()
        .order_by("-season")
    )


def all_seasons():
    return list(
        Race.objects.values_list("season", flat=True).distinct().order_by("-season")
    )


def latest_season_with_results():
    return Race.objects.filter(results__isnull=False).aggregate(season=Max("season"))["season"]


def season_calendar(season):
    """Races of a season with winner and start time attached, plus the next race."""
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
    return races, (upcoming[0] if upcoming else None)


def race_result_rows(race):
    """Results of a race with team colour and grid-to-finish change attached."""
    results = list(race.results.select_related("driver", "team").order_by("position"))
    classified = (RaceResult.ResultStatus.FINISHED, RaceResult.ResultStatus.LAPPED)
    for result in results:
        color = result.team.color if result.team else FALLBACK_COLOR
        result.color = color
        result.text_color = text_on(color)
        has_delta = result.grid and result.position and result.status in classified
        result.delta = result.grid - result.position if has_delta else None
    return results


def neighbouring_races(race):
    previous_race = (
        Race.objects.filter(season=race.season, round__lt=race.round).order_by("-round").first()
    )
    next_race = (
        Race.objects.filter(season=race.season, round__gt=race.round).order_by("round").first()
    )
    return previous_race, next_race


# Drivers

def drivers_for_list(show):
    drivers = Driver.objects.select_related("team")
    if show == "current":
        return drivers.filter(is_active=True).order_by("team__name", "last_name")
    return drivers.order_by("last_name", "first_name")


def driver_age(driver):
    if not driver.date_of_birth:
        return None
    today = timezone.localdate()
    born = driver.date_of_birth
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def driver_stats(driver, career):
    """Headline numbers for the driver page, from the seasons loaded on the site."""
    points = sum(float(row["total_points"]) for row in career)
    return [
        ("Races", sum(row["races"] for row in career)),
        ("Wins", sum(row["wins"] for row in career)),
        ("Podiums", sum(row["podiums"] for row in career)),
        ("Fastest laps", driver.results.filter(fastest_lap=True).count()),
        ("Points", f"{points:g}"),
    ]


def recent_results(driver, limit=8):
    results = list(
        driver.results.select_related("race", "team").order_by("-race__date")[:limit]
    )
    for result in results:
        result.color = result.team.color if result.team else FALLBACK_COLOR
    return results