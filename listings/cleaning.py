"""CSV деректерін Pandas арқылы тексеру және тазарту (Django-ға тәуелсіз)."""
import pandas as pd
from .constants import DISTRICT_LABELS, KIND_LABELS

REQUIRED_COLUMNS = ["listing_code", "listed_at", "district", "kind", "rooms", "price"]
ALL_COLUMNS = REQUIRED_COLUMNS + ["description"]
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def clean_listings_df(raw, tz="Asia/Almaty"):
    """Шикі DataFrame-ді тексеріп, жарамды жолдар мен тазалау есебін қайтарады."""
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError("CSV файлында міндетті бағандар жоқ: " + ", ".join(missing))

    df = raw.copy()
    if "description" not in df.columns:
        df["description"] = ""
    df = df[ALL_COLUMNS]

    # 1. Артық бос орындарды алып тастау және мәтінге айналдыру
    for col in ALL_COLUMNS:
        df[col] = df[col].fillna("").astype(str).str.strip()

    # 2. Кодтарды constants.py кілттеріне сәйкестендіру (бас/кіші әріпке тәуелсіз)
    district_map = {k.lower(): k for k in DISTRICT_LABELS}
    kind_map = {k.lower(): k for k in KIND_LABELS}

    df["listing_code"] = df["listing_code"].str.upper()
    df["district"] = df["district"].str.lower().map(district_map).fillna("")
    df["kind"] = df["kind"].str.lower().map(kind_map).fillna("")

    report = {"total": len(df)}

    # 3. Уақыт форматын тексеру
    ts = pd.to_datetime(df["listed_at"], format=TIME_FORMAT, errors="coerce")
    ts = ts.dt.tz_localize(tz, ambiguous="NaT", nonexistent="NaT")
    bad_ts = ts.isna()
    report["invalid_timestamp"] = int(bad_ts.sum())
    df = df.assign(listed_at=ts)[~bad_ts].copy()

    # 4. Аудан мен нысан түрін тексеру
    ok_cat = df["district"].isin(DISTRICT_LABELS) & df["kind"].isin(KIND_LABELS)
    report["invalid_category"] = int((~ok_cat).sum())
    df = df[ok_cat].copy()

    # 5. Бөлме саны мен бағаны тексеру
    rooms_num = pd.to_numeric(df["rooms"], errors="coerce")
    price_num = pd.to_numeric(df["price"], errors="coerce")
    ok_num = rooms_num.notna() & price_num.notna() & (rooms_num >= 0) & (price_num > 0)
    report["invalid_numbers"] = int((~ok_num).sum())
    df = df[ok_num].copy()
    df["rooms"] = rooms_num[ok_num].astype(int)
    df["price"] = price_num[ok_num].astype(int)

    # 6. Ұзындықты шектеу және қайталанатын жолдарды өшіру
    df["listing_code"] = df["listing_code"].str.slice(0, 20)
    df["description"] = df["description"].str.slice(0, 255)

    before = len(df)
    df = df.drop_duplicates(subset=["listing_code"])
    report["duplicates"] = before - len(df)

    df = df.reset_index(drop=True)
    report["valid"] = len(df)
    report["skipped"] = report["total"] - report["valid"]
    return df, report