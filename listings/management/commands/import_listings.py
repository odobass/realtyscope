import csv
from datetime import datetime
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from listings.constants import DISTRICT_LABELS, KIND_LABELS
from listings.models import Listing


class Command(BaseCommand):
    help =

    def add_arguments(self, parser):
        parser.add_argument("csv_path", help="CSV файлының жолы")
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Жүктеуден бұрын бар жазбаларды өшіру",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            deleted, _ = Listing.objects.all().delete()
            self.stdout.write(f"Өшірілді: {deleted}")

        items = []
        try:
            with open(options["csv_path"], newline="", encoding="utf-8-sig") as f:
                for line_no, row in enumerate(csv.DictReader(f), start=2):
                    if row["district"] not in DISTRICT_LABELS or row["kind"] not in KIND_LABELS:
                        self.stderr.write(f"{line_no}-жол өткізілді: белгісіз аудан немесе түр")
                        continue
                    naive = datetime.strptime(row["listed_at"], "%Y-%m-%d %H:%M:%S")
                    items.append(
                        Listing(
                            listed_at=timezone.make_aware(naive),
                            listing_code=row["listing_code"],
                            district=row["district"],
                            kind=row["kind"],
                            rooms=int(row["rooms"]),
                            price=int(row["price"]),
                            description=row["description"],
                        )
                    )
        except FileNotFoundError as exc:
            raise CommandError(f"Файл табылмады: {options['csv_path']}") from exc
        except (KeyError, ValueError) as exc:
            raise CommandError(f"CSV форматы қате: {exc}") from exc

        Listing.objects.bulk_create(items, batch_size=500)
        self.stdout.write(self.style.SUCCESS(f"Жүктелді: {len(items)} хабарландыру"))