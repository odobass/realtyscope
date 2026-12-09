"""Django ORM мен Pandas арасындағы көпір."""
import pandas as pd
from django.conf import settings
from .models import Listing

FIELDS = [
    "id",
    "listed_at",
    "listing_code",
    "district",
    "kind",
    "rooms",
    "price",
    "description",
]


def get_listings_dataframe(queryset=None):
    """QuerySet-ті DataFrame-ге айналдырады (уақыт жергілікті белдеуге ауысады)."""
    qs = Listing.objects.all() if queryset is None else queryset
    df = pd.DataFrame(list(qs.values(*FIELDS)), columns=FIELDS)
    if not df.empty:
        df["listed_at"] = pd.to_datetime(df["listed_at"], utc=True).dt.tz_convert(
            settings.TIME_ZONE
        )
    return df
def import_listings_df(df):
    """Тазартылған DataFrame-ді базаға жазады."""
    before_count = Listing.objects.count()
    items = [
        Listing(
            listing_code=row.listing_code,
            listed_at=row.listed_at.to_pydatetime(),
            district=row.district,
            kind=row.kind,
            rooms=row.rooms,
            price=row.price,
            description=row.description,
        )
        for row in df.itertuples(index=False)
    ]
    Listing.objects.bulk_create(items, batch_size=500, ignore_conflicts=True)
    return Listing.objects.count() - before_count