from django.db.models import Count, F, Q, Sum
from django.urls import reverse
from .models import RaceResult

FALLBACK_COLOR = "#e10600"


def _aggregates():
    return {
        "total_points": Sum(F("points") + F("sprint_points")),
        "wins": Count("id", filter=Q(position=1)),
        "podiums": Count("id", filter=Q(position__lte=3)),
        "races": Count("id"),        
    }


def _text_on(hex_color):
    """Pick black or white text that stays readable on a team color."""
    value = (hex_color or "").lstrip("#")
    if len(value) != 6:
        return "#ffffff"
    try:
        r, g, b = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return "#ffffff"
    return "#0b0b0f" if 0.299 * r + 0.587 * g + 0.114 * b > 150 else "#ffffff"


def _finish(rows):
    leader = float(rows[0]["total_points"]) if rows else 0
    for position, row in enumerate(rows, start=1):
        points = float(row["total_points"])
        row["position"] = position
        row["gap"] = leader - points
        row["pct"] = round(points / leader * 100) if leader else 0
        row["text_color"] = _text_on(row["color"])
    return rows


def driver_standings(season):
    results = RaceResult.objects.filter(race__season=season)
    rows = list(
        results.values("driver_id", "driver__first_name", "driver__last_name", "driver__slug")
        .annotate(**_aggregates())
        .order_by("-total_points", "-wins", "-podiums", "driver__last_name")
    )

    # A driver's team for the season is the team of their latest race.
    latest_team = {}
    for driver_id, name, color in (
        results.exclude(team=None)
        .order_by("race__round")
        .values_list("driver_id", "team__name", "team__color")
    ):
        latest_team[driver_id] = (name, color)

    for row in rows:
        name, color = latest_team.get(row["driver_id"], ("", FALLBACK_COLOR))
        row.update(
            prefix=row["driver__first_name"],
            title=row["driver__last_name"],
            subtitle=name,
            color=color,
            url=reverse("racing:driver_detail", kwargs={"slug": row["driver__slug"]}),
        )
    return _finish(rows)


def constructor_standings(season):
    rows = list(
        RaceResult.objects.filter(race__season=season)
        .exclude(team=None)
        .values("team_id", "team__name", "team__nationality", "team__color")
        .annotate(**_aggregates())
        .order_by("-total_points", "-wins", "team__name")
    )
    for row in rows:
        row.update(
            prefix="",
            title=row["team__name"],
            subtitle=row["team__nationality"],
            color=row["team__color"],
        )
    return _finish(rows)


def driver_career(driver):
    """One standings row per season the driver took part in, newest first."""
    seasons = (
        RaceResult.objects.filter(driver=driver)
        .values_list("race__season", flat=True)
        .distinct()
        .order_by("-race__season")
    )
    rows = []
    for season in seasons:
        for row in driver_standings(season):
            if row["driver_id"] == driver.id:
                row["season"] = season
                rows.append(row)
                break
    return rows