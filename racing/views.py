from django.shortcuts import render

from .models import Race
from .standings import constructor_standings, driver_standings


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