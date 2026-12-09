import io
import time
import pandas as pd
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from . import analytics, charts, cleaning, services
from .forms import UploadForm
import time
from django.conf import settings
from . import analytics, charts, services
from django.conf import settings
from . import analytics, charts, services
from datetime import datetime
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from .constants import DISTRICT_LABELS, KIND_LABELS
from .models import Listing
from . import analytics, services

ALLOWED_ORDERINGS = {"listed_at", "-listed_at", "price", "-price"}


def listing_list(request):
    listings = Listing.objects.all()
    district = request.GET.get("district", "")
    kind = request.GET.get("kind", "")
    q = request.GET.get("q", "").strip()
    date_str = request.GET.get("date", "").strip()
    ordering = request.GET.get("ordering", "").strip()

    if district in DISTRICT_LABELS:
        listings = listings.filter(district=district)
    if kind in KIND_LABELS:
        listings = listings.filter(kind=kind)
    if q:
        listings = listings.filter(Q(listing_code__icontains=q) | Q(description__icontains=q))
    if date_str:
        try:
            parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            listings = listings.filter(listed_at__date=parsed_date)
        except ValueError:
            pass
    if ordering in ALLOWED_ORDERINGS:
        listings = listings.order_by(ordering)

    page_obj = Paginator(listings, 20).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    context = {
        "page_obj": page_obj,
        "districts": list(DISTRICT_LABELS.items()),
        "kinds": list(KIND_LABELS.items()),
        "selected": {
            "district": district,
            "kind": kind,
            "q": q,
            "date": date_str,
            "ordering": ordering,
        },
        "querystring": params.urlencode(),
    }
    return render(request, "listings/listing_list.html", context)


def listing_detail(request, code):
    item = get_object_or_404(Listing, listing_code=code)
    return render(request, "listings/listing_detail.html", {"item": item})
def analytics_page(request):
    """Pandas талдауы: кестелер HTML түрінде шығады."""
    try:
        threshold = max(0, min(int(request.GET.get("threshold", 0)), 10_000_000_000))
    except ValueError:
        threshold = 0

    df = services.get_listings_dataframe()
    context = {
        "stats": analytics.summary(df),
        "threshold": threshold,
        "district_table": analytics.to_table(
            analytics.by_district(df),
            {"label": "Аудан", "count": "Саны", "share": "Үлесі, %"},
        ),
        "kind_table": analytics.to_table(
            analytics.by_kind(df),
            {"label": "Нысан түрі", "count": "Саны", "share": "Үлесі, %"},
        ),
        "price_stats_table": analytics.to_table(
            analytics.district_price_stats(df),
            {
                "district_name": "Аудан",
                "count": "Хабарландыру",
                "avg_price": "Орташа баға (₸)",
                "min_price": "Ең төмен (₸)",
                "max_price": "Ең жоғары (₸)",
            },
        ),
        "expensive_table": analytics.to_table(
            analytics.expensive_listings(df, threshold=threshold),
            {
                "listing_code": "Коды",
                "district_name": "Аудан",
                "kind_name": "Түрі",
                "rooms": "Бөлме",
                "price": "Бағасы (₸)",
                "time_str": "Уақыты",
            },
        ),
    }
    return render(request, "listings/analytics.html", context)
def chart_paths(files):
    """Файл аттарын {% static %} үшін 'listings/charts/...' жолдарына айналдыру."""
    return {key: f"listings/charts/{name}" for key, name in files.items()}


def charts_page(request):
    """Matplotlib графиктерін PNG етіп сақтап, бетте көрсету."""
    df = services.get_listings_dataframe()
    files = charts.build_all(df, settings.CHARTS_DIR)
    context = {"charts": chart_paths(files), "stamp": int(time.time())}
    return render(request, "listings/charts.html", context)
@login_required
def upload(request):
    """CSV жүктеу -> Pandas арқылы тазарту -> базаға сақтау."""
    report = None
    if request.method == "POST":
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data["csv_file"]
            try:
                raw = pd.read_csv(
                    io.BytesIO(uploaded.read()),
                    dtype=str,
                    keep_default_na=False,
                    encoding="utf-8-sig",
                )
                clean, report = cleaning.clean_listings_df(raw, settings.TIME_ZONE)
            except ValueError as exc:
                form.add_error("csv_file", f"Файлды оқу мүмкін болмады: {exc}")
            else:
                report["saved"] = services.import_listings_df(clean)
                report["already_in_db"] = report["valid"] - report["saved"]
                messages.success(request, f"{report['saved']} жаңа хабарландыру базаға сақталды.")
    else:
        form = UploadForm()
    return render(request, "listings/upload.html", {"form": form, "report": report})
def toggle_compare(request, pk):
    get_object_or_404(Listing, pk=pk)
    compare_ids = request.session.get("compare_ids", [])

    if pk in compare_ids:
        compare_ids.remove(pk)
    elif len(compare_ids) < 4:  # Ең көбі 4 нысанды қатар салыстыруға болады
        compare_ids.append(pk)

    request.session["compare_ids"] = compare_ids
    next_url = request.GET.get("next") or request.META.get("HTTP_REFERER") or "/compare/"
    return redirect(next_url)


def clear_compare(request):
    request.session["compare_ids"] = []
    return redirect("/compare/")


def compare_listings(request):
    compare_ids = request.session.get("compare_ids", [])
    listings_map = {obj.pk: obj for obj in Listing.objects.filter(pk__in=compare_ids)}
    ordered_objs = [listings_map[pk] for pk in compare_ids if pk in listings_map]

    # Егер базадан өшірілген нысан болса, сессияны тазалау
    if len(ordered_objs) != len(compare_ids):
        request.session["compare_ids"] = [obj.pk for obj in ordered_objs]

    items = []
    for obj in ordered_objs:
        district_label = obj.get_district_display() if hasattr(obj, "get_district_display") else obj.district
        kind_label = obj.get_kind_display() if hasattr(obj, "get_kind_display") else obj.kind
        items.append({
            "obj": obj,
            "district": district_label or obj.district,
            "kind": kind_label or obj.kind,
        })

    min_price = min((x.price for x in ordered_objs), default=None) if len(ordered_objs) >= 2 else None
    max_rooms = max((x.rooms for x in ordered_objs), default=None) if len(ordered_objs) >= 2 else None

    return render(request, "listings/compare.html", {
        "items": items,
        "min_price": min_price,
        "max_rooms": max_rooms,
    })