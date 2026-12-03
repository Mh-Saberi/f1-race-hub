from datetime import datetime, timezone
from decimal import Decimal


from django.db.models import Max
from django.db import transaction
from django.utils.text import slugify

from . import jolpica
from .models import Circuit, Driver, Race, RaceResult, RaceSession, Team

SESSION_KEYS = {
    "FirstPractice": RaceSession.SessionType.FP1,
    "SecondPractice": RaceSession.SessionType.FP2,
    "ThirdPractice": RaceSession.SessionType.FP3,
    "SprintQualifying": RaceSession.SessionType.SPRINT_QUALI,
    "SprintShootout": RaceSession.SessionType.SPRINT_QUALI,
    "Sprint": RaceSession.SessionType.SPRINT,
    "Qualifying": RaceSession.SessionType.QUALIFYING,
}

# API has no team colors; used only when a team is created. Edit others in admin.
TEAM_COLORS = {
    "ferrari": "#dc0000",
    "mercedes": "#27f4d2",
    "red_bull": "#3671c6",
    "mclaren": "#ff8000",
    "aston_martin": "#229971",
    "alpine": "#ff87bc",
    "williams": "#64c4ff",
    "haas": "#b6babd",
    "rb": "#6692ff",
    "sauber": "#52e252",
}


def _slug(external_id):
    return external_id.replace("_", "-")

def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_start(info):
    if not info or not info.get("date"):
        return None
    time_part = info.get("time") or "00:00:00Z"
    value = datetime.fromisoformat(f"{info['date']}T{time_part}".replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value


def _map_status(text):
    Status = RaceResult.ResultStatus
    text = (text or "").strip()
    if text == "Finished":
        return Status.FINISHED
    if text.startswith("+") and "Lap" in text:
        return Status.LAPPED
    if text == "Disqualified":
        return Status.DISQUALIFIED
    if text == "Did not start":
        return Status.DID_NOT_START
    return Status.RETIRED


def upsert_circuit(data):
    location = data.get("Location", {})
    defaults = {
        "name": data["circuitName"],
        "locality": location.get("locality", ""),
        "country": location.get("country", ""),
        "latitude": _to_float(location.get("lat")),
        "longitude": _to_float(location.get("long")),
    }
    circuit, _ = Circuit.objects.update_or_create(
        jolpica_id=data["circuitId"],
        defaults=defaults,
        create_defaults={**defaults, "slug": _slug(data["circuitId"])},
    )
    return circuit


def upsert_team(data):
    defaults = {
        "name": data["name"],
        "nationality": data.get("nationality", ""),
    }
    team, _ = Team.objects.update_or_create(
        jolpica_id=data["constructorId"],
        defaults=defaults,
        create_defaults={
            **defaults,
            "slug": _slug(data["constructorId"]),
            "color": TEAM_COLORS.get(data["constructorId"], "#e10600"),
        },
    )
    return team


def upsert_driver(data):
    number = str(data.get("permanentNumber", ""))
    defaults = {
        "first_name": data["givenName"],
        "last_name": data["familyName"],
        "code": data.get("code", ""),
        "number": int(number) if number.isdigit() else None,
        "nationality": data.get("nationality", ""),
        "date_of_birth": data.get("dateOfBirth") or None,
    }
    driver, _ = Driver.objects.update_or_create(
        jolpica_id=data["driverId"],
        defaults=defaults,
        create_defaults={**defaults, "slug": _slug(data["driverId"])},
    )
    return driver


def upsert_race(data):
    circuit = upsert_circuit(data["Circuit"])
    season = int(data["season"])
    round_number = int(data["round"])
    defaults = {
        "name": data["raceName"],
        "circuit": circuit,
        "date": data["date"],
        "jolpica_id": f"{season}-{round_number}",
    }
    race, _ = Race.objects.update_or_create(
        season=season,
        round=round_number,
        defaults=defaults,
        create_defaults={**defaults, "slug": slugify(data["raceName"])},
    )

    for key, session_type in SESSION_KEYS.items():
        info = data.get(key)
        if info:
            RaceSession.objects.update_or_create(
                race=race,
                session_type=session_type,
                defaults={"start_time": _parse_start(info)},
            )
    RaceSession.objects.update_or_create(
        race=race,
        session_type=RaceSession.SessionType.RACE,
        defaults={"start_time": _parse_start({"date": data["date"], "time": data.get("time")})},
    )
    return race


def upsert_result(race, row):
    driver = upsert_driver(row["Driver"])
    team = upsert_team(row["Constructor"])
    result, _ = RaceResult.objects.update_or_create(
        race=race,
        driver=driver,
        defaults={
            "team": team,
            "grid": int(row.get("grid", 0)),
            "position": int(row["position"]),
            "position_text": row.get("positionText", ""),
            "points": Decimal(row.get("points", "0")),
            "laps": int(row.get("laps", 0)),
            "fastest_lap": row.get("FastestLap", {}).get("rank") == "1",
            "finish_time": row.get("Time", {}).get("time", ""),
            "fastest_lap_time": row.get("FastestLap", {}).get("Time", {}).get("time", ""),
            "status": _map_status(row.get("status")),
        },
    )
    return result


def refresh_driver_teams(driver_ids):
    """Set each driver's current team to the team of their most recent result."""
    for driver in Driver.objects.filter(id__in=driver_ids):
        latest = (
            driver.results.exclude(team=None)
            .select_related("team")
            .order_by("-race__date")
            .first()
        )
        if latest and driver.team_id != latest.team_id:
            driver.team = latest.team
            driver.save(update_fields=["team"])


def refresh_active_flags():
    """Mark teams and drivers that have results in the latest season as active."""
    latest = Race.objects.filter(results__isnull=False).aggregate(season=Max("season"))["season"]
    if latest is None:
        return
    Team.objects.update(is_active=False)
    Driver.objects.update(is_active=False)
    Team.objects.filter(results__race__season=latest).update(is_active=True)
    Driver.objects.filter(results__race__season=latest).update(is_active=True)
    
    
def sync_season(season="current"):
    # Fetch everything first: if the API fails, nothing is written.
    races_data = jolpica.fetch_races(season)
    results_data = jolpica.fetch_results(season)
    sprints_data = jolpica.fetch_sprints(season)

    with transaction.atomic():
        races = {}
        for data in races_data:
            race = upsert_race(data)
            races[(race.season, race.round)] = race

        result_count = 0
        driver_ids = set()
        for race_data in results_data:
            race = races.get((int(race_data["season"]), int(race_data["round"])))
            if race is None:
                continue
            for row in race_data.get("Results", []):
                result = upsert_result(race, row)
                driver_ids.add(result.driver_id)
                result_count += 1

        for race_data in sprints_data:
            race = races.get((int(race_data["season"]), int(race_data["round"])))
            if race is None:
                continue
            for row in race_data.get("SprintResults", []):
                RaceResult.objects.filter(
                    race=race, driver__jolpica_id=row["Driver"]["driverId"]
                ).update(sprint_points=Decimal(row.get("points", "0")))

        refresh_driver_teams(driver_ids)

    return {"races": len(races), "results": result_count}