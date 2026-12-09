"""Matplotlib графиктерін PNG файл ретінде сақтау (Django-ға тәуелсіз)."""
import threading
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # терезесіз режим: графикті экранға емес, файлға сақтау

import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from . import analytics  # noqa: E402

BAR_COLOR = "#2F5D8A"
KIND_COLORS = ["#2F5D8A", "#4C9BE8", "#F2B134", "#E8743B", "#7A5C99", "#2E8B57"]

_lock = threading.Lock()


def _finish(fig, out_dir, name):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out / name, dpi=220)
    plt.close(fig)  # жадты босату
    return name


def _no_data(ax):
    ax.text(
        0.5, 0.5, "Деректер жоқ",
        ha="center", va="center",
        transform=ax.transAxes, fontsize=14, color="#666"
    )
    ax.set_axis_off()


def listings_by_district(df, out_dir):
    """Аудандар бойынша көлденең бағаналы график."""
    data = analytics.by_district(df).sort_values("count")
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    if data["count"].sum() == 0:
        _no_data(ax)
    else:
        bars = ax.barh(data["label"], data["count"], color=BAR_COLOR)
        ax.bar_label(bars, padding=3)
        ax.set_xlim(0, data["count"].max() * 1.15)
        ax.set_xlabel("Хабарландыру саны")
        ax.set_title("Аудандар бойынша хабарландырулар")
        ax.spines[["top", "right"]].set_visible(False)
    return _finish(fig, out_dir, "listings_by_district.png")


def kind_share(df, out_dir):
    """Нысан түрлерінің үлесі (дөңгелек диаграмма)."""
    data = analytics.by_kind(df)
    data = data[data["count"] > 0]
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    if data.empty:
        _no_data(ax)
    else:
        labels = [
            f"{label}\n{count} ({share:.0f}%)"
            for label, count, share in zip(data["label"], data["count"], data["share"])
        ]
        ax.pie(
            data["count"],
            labels=labels,
            colors=KIND_COLORS[: len(data)],
            startangle=90,
            counterclock=False,
            wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        )
        ax.set_title("Нысан түрлері бойынша үлес")
    return _finish(fig, out_dir, "kind_share.png")


def listings_per_day(df, out_dir):
    """Күн сайынғы хабарландырулар динамикасы (сызықтық график)."""
    data = analytics.per_day(df)
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    if data.empty:
        _no_data(ax)
    else:
        ax.plot(data["date"], data["count"], marker="o", color=BAR_COLOR)
        ax.set_title("Күн сайынғы хабарландырулар саны")
        ax.set_ylabel("Хабарландыру саны")
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", alpha=0.3)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
        ax.spines[["top", "right"]].set_visible(False)
        fig.autofmt_xdate()
    return _finish(fig, out_dir, "listings_per_day.png")


def avg_price_by_district(df, out_dir):
    """Әр аудандағы орташа баға (млн ₸)."""
    data = analytics.district_price_stats(df).sort_values("avg_price")
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    if data.empty:
        _no_data(ax)
    else:
        values_mln = data["avg_price"] / 1_000_000
        bars = ax.barh(data["district_name"], values_mln, color="#7A5C99")
        ax.bar_label(bars, fmt="%.1f млн", padding=3)
        ax.set_xlim(0, values_mln.max() * 1.18)
        ax.set_xlabel("Орташа баға (млн ₸)")
        ax.set_title("Аудандар бойынша орташа баға")
        ax.spines[["top", "right"]].set_visible(False)
    return _finish(fig, out_dir, "avg_price_by_district.png")


def build_all(df, out_dir):
    """Барлық графикті салып, {кілт: файл аты} сөздігін қайтарады."""
    with _lock:
        return {
            "by_district": listings_by_district(df, out_dir),
            "by_kind": kind_share(df, out_dir),
            "per_day": listings_per_day(df, out_dir),
            "avg_price": avg_price_by_district(df, out_dir),
        }