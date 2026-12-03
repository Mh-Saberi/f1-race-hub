from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from racing import services
from racing.jolpica import JolpicaError
from racing.models import SyncLog


class Command(BaseCommand):
    help = "Sync F1 races, drivers, teams and results from Jolpica-F1."

    def add_arguments(self, parser):
        parser.add_argument(
            "--season",
            nargs="+",
            default=["current"],
            help="Season year(s) or 'current'. Example: --season 2024 2025",
        )

    def handle(self, *args, **options):
        started = timezone.now()
        seasons = options["season"]
        races = results = 0

        try:
            for season in seasons:
                self.stdout.write(f"Syncing {season}...")
                stats = services.sync_season(season)
                races += stats["races"]
                results += stats["results"]
                self.stdout.write(
                    self.style.SUCCESS(f"  {stats['races']} races, {stats['results']} results")
                )
            services.refresh_active_flags()
        except JolpicaError as exc:
            SyncLog.objects.create(
                status=SyncLog.Status.FAILED,
                summary=str(exc),
                started_at=started,
                finished_at=timezone.now(),
            )
            raise CommandError(str(exc))

        SyncLog.objects.create(
            status=SyncLog.Status.SUCCESS,
            items_updated=races + results,
            summary=f"Seasons {', '.join(seasons)}: {races} races, {results} results",
            started_at=started,
            finished_at=timezone.now(),
        )