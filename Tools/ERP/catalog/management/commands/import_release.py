from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from catalog.services import ReleaseImportError, import_release


class Command(BaseCommand):
    help = "Import an immutable hardware release and its assembly guide snapshots"

    def add_arguments(self, parser):
        parser.add_argument("release_key", help="Manifest key, for example CHASSIS-C2-C")
        parser.add_argument(
            "--repository",
            type=Path,
            default=settings.REPOSITORY_ROOT,
            help="Documentation repository root",
        )

    def handle(self, *args, **options):
        try:
            release, created = import_release(options["repository"], options["release_key"])
        except (ReleaseImportError, FileNotFoundError, KeyError) as error:
            raise CommandError(str(error)) from error
        if not created:
            self.stdout.write(self.style.SUCCESS(f"{release.key} is already imported; no changes made"))
            return
        summary = release.import_summary
        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {release.key}: {summary['bom_lines']} BOM lines, "
                f"{summary['guide_documents']} guide documents, {summary['parts']} parts, "
                f"{summary['part_numbers']} part-number records"
            )
        )
