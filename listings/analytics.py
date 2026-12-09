"""Pandas арқылы жылжымайтын мүлік деректерін талдау (Django-ға тәуелсіз)."""
import pandas as pd
from .constants import DISTRICT_LABELS, KIND_LABELS


def summary(df):
    """Басты көрсеткіштер (KPI)."""
    if df.empty:
        return {
            "total": 0,
            "avg_price": 0,
            "max_price": 0,
            "night_count": 0,
            "districts_count": 0,
        }
    hours = df["listed_at"].dt.hour
    night_mask = (hours >= 22) | (hours < 6)
    return {
        "total": int(len(df)),
        "avg_price": int(round(df["price"].mean())),
        "max_price": int(df["price"].max()),
        "night_count": int(night_mask.sum()),
        "districts_count": int(df["district"].nunique()),
    }


def _count_by(df, column, labels):
    """Бағанды топтап санау; барлық кілт (нөлдік те) кестеде қалады."""
    counts = df.groupby(column).size().reindex(list(labels), fill_value=0)
    out = counts.rename("count").rename_axis(column).reset_index()
    out["label"] = out[column].map(labels)
    total = int(out["count"].sum())
    out["share"] = (out["count"] / total * 100).round(1) if total else 0.0
    return out[[column, "label", "count", "share"]]


def by_district(df):
    """Аудандар бойынша хабарландыру саны (көптен азға қарай)."""
    out = _count_by(df, "district", DISTRICT_LABELS)
    return out.sort_values("count", ascending=False).reset_index(drop=True)


def by_kind(df):
    """Нысан түрі бойынша хабарландыру саны."""
    out = _count_by(df, "kind", KIND_LABELS)
    return out.sort_values("count", ascending=False).reset_index(drop=True)


def per_day(df):
    """Күн сайынғы хабарландырулар саны (бос күндер 0 болып кіреді)."""
    if df.empty:
        return pd.DataFrame({"date": [], "count": []})
    counts = df["listed_at"].dt.date.value_counts().sort_index()
    full = pd.date_range(counts.index.min(), counts.index.max(), freq="D").date
    counts = counts.reindex(full, fill_value=0)
    return pd.DataFrame({"date": full, "count": counts.to_numpy()})


def district_price_stats(df):
    """Әр аудан бойынша баға статистикасы (groupby + agg)."""
    columns = ["district_name", "count", "avg_price", "min_price", "max_price"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    out = (
        df.groupby("district")
        .agg(
            count=("id", "size"),
            avg_price=("price", "mean"),
            min_price=("price", "min"),
            max_price=("price", "max"),
        )
        .reset_index()
        .sort_values(["count", "avg_price"], ascending=False)
        .reset_index(drop=True)
    )
    out["district_name"] = out["district"].map(DISTRICT_LABELS)
    out["avg_price"] = out["avg_price"].round().astype(int)
    return out[columns]


def expensive_listings(df, threshold=0):
    """Бағасы көрсетілген шектен (threshold) кем емес хабарландырулар."""
    columns = ["listing_code", "district_name", "kind_name", "rooms", "price", "time_str"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    filtered = df[df["price"] >= threshold].sort_values("price", ascending=False).copy()
    if filtered.empty:
        return pd.DataFrame(columns=columns)
    filtered["district_name"] = filtered["district"].map(DISTRICT_LABELS)
    filtered["kind_name"] = filtered["kind"].map(KIND_LABELS)
    filtered["time_str"] = filtered["listed_at"].dt.strftime("%d.%m.%Y %H:%M")
    return filtered[columns].reset_index(drop=True)


def to_table(df, headers=None):
    """DataFrame-ді қауіпсіз HTML кестесіне айналдыру (escape=True әдепкіде қосулы)."""
    if headers:
        df = df[list(headers)].rename(columns=headers)
    return df.to_html(classes="table", index=False, border=0, na_rep="—")