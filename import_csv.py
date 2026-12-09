import csv
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "realtyscope.settings")
django.setup()

from listings.models import Listing

with open("data/listings.csv", mode="r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        Listing.objects.update_or_create(
            listing_code=row["listing_code"].strip(),
            defaults={
                "district": row["district"].strip(),
                "kind": row["kind"].strip(),
                "listed_at": row["listed_at"].strip(),
                "rooms": int(row["rooms"]),
                "price": int(row["price"]),
            },
        )

print("Барлығы базаға жүктелді:", Listing.objects.count())