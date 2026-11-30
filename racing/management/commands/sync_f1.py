from django.core.management.base import BaseCommand, CommandError

from racing import services
from racing.jolpica import JolpicaError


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
        for season in options["season"]:
            self.stdout.write(f"Syncing {season}...")
            try:
                stats = services.sync_season(season)
            except JolpicaError as exc:
                raise CommandError(str(exc))
            self.stdout.write(
                self.style.SUCCESS(f"  {stats['races']} races, {stats['results']} results")
            )