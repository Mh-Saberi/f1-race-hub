from datetime import datetime, time, timezone as dt_timezone

from django.utils import timezone

from .models import Race, RaceSession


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