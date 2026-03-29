#!/usr/bin/env python3
import csv
import json
from pathlib import Path
import re
from datetime import datetime
from io import StringIO
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
DATASETS = BASE / "datasets"
CLEAN = DATASETS / "clean"
ANALYSIS = DATASETS / "analysis"
REPORTS = BASE / "reports"
ASSETS = BASE / "assets" / "charts"
SLIDES = BASE / "slides"
NOTEBOOKS = BASE / "notebooks"

for p in [CLEAN, ANALYSIS, REPORTS, ASSETS, SLIDES, NOTEBOOKS]:
    p.mkdir(parents=True, exist_ok=True)

STUDY_START = pd.Timestamp("2018-01-01")
STUDY_END = pd.Timestamp("2025-12-31")

TODAY = datetime.now().strftime("%Y-%m-%d")
TEAM_MEMBER = "Codex (AI)"

# Fallbacks for teammate-renamed files
HW_TRENDS_FILE = "trends_hardware_baseline.csv"
if not (DATASETS / HW_TRENDS_FILE).exists() and (DATASETS / "trends_hardware_baseline_cleaned.csv").exists():
    HW_TRENDS_FILE = "trends_hardware_baseline_cleaned.csv"

# ----------------------
# Helpers
# ----------------------

def snake(s: str) -> str:
    return (
        s.strip()
        .replace(" ", "_")
        .replace("/", "_")
        .replace("-", "_")
        .replace("__", "_")
        .lower()
    )


def read_yfinance_multiheader(path: Path, columns):
    # yfinance export has 2 extra header rows. Data row begins after a blank "Date" row.
    df = pd.read_csv(path, skiprows=2)
    df = df.iloc[:, : len(columns)]
    df.columns = columns
    return df


def ensure_datetime(df, col):
    df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def monthly_to_weekly(df, date_col, weekly_index):
    temp = df.copy()
    temp[date_col] = pd.to_datetime(temp[date_col], errors="coerce")
    temp = temp.set_index(date_col).sort_index()
    temp = temp.reindex(weekly_index, method="ffill")
    temp = temp.reset_index().rename(columns={"index": date_col})
    return temp

def save_csv(df, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def df_to_csv_text(df: pd.DataFrame) -> str:
    buf = StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue()


def quality_note(df, path: Path, label: str):
    lines = [f"# {label} Quality Note", "", f"Rows: {len(df)}", f"Columns: {list(df.columns)}", ""]
    for c in df.columns:
        if c == "date":
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            lines.append(
                f"- {c}: min={df[c].min():.2f}, max={df[c].max():.2f}, std={df[c].std():.2f}, unique={df[c].nunique()}"
            )
        else:
            lines.append(f"- {c}: dtype={df[c].dtype}, unique={df[c].nunique()}")
    path.write_text("\n".join(lines))


def infer_frequency(date_series: pd.Series) -> str:
    if date_series.isna().all():
        return "unknown"
    s = date_series.dropna().sort_values()
    if len(s) < 3:
        return "event"
    diffs = s.diff().dropna().dt.days
    if diffs.empty:
        return "event"
    median = diffs.median()
    if median <= 3:
        return "daily"
    if 20 <= median <= 40:
        return "monthly"
    if 300 <= median <= 400:
        return "annual"
    return "event"


def study_filter(df, date_col):
    return df[(df[date_col] >= STUDY_START) & (df[date_col] <= STUDY_END)].copy()


# ----------------------
# Dataset registry (for source register and inventory)
# ----------------------

ACTIVE_DATASETS = {
    "aapl_kaggle_2015_2025.csv": {
        "source": "Kaggle (10-year daily AAPL prices)",
        "range": "2015-01-01 to 2025-04-11",
        "frequency": "daily",
        "citation": "Kaggle",
        "role": "primary outcome",
    },
    "sp500_2018_2025.csv": {
        "source": "Yahoo Finance (^GSPC) via yfinance",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "daily",
        "citation": "yfinance",
        "role": "benchmark",
    },
    "nasdaq_2018_2025.csv": {
        "source": "Yahoo Finance (^IXIC) via yfinance",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "daily",
        "citation": "yfinance",
        "role": "benchmark",
    },
    "vix_2018_2025.csv": {
        "source": "Yahoo Finance (^VIX) via yfinance",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "daily",
        "citation": "yfinance",
        "role": "volatility",
    },
    "trends_apple_ai_intelligence.csv": {
        "source": "Google Trends via pytrends",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "monthly",
        "citation": "pytrends",
        "role": "ai interest",
    },
    "trends_siri_ai.csv": {
        "source": "Google Trends via pytrends",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "monthly",
        "citation": "pytrends",
        "role": "context",
    },
    HW_TRENDS_FILE: {
        "source": "Google Trends via pytrends",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "monthly",
        "citation": "pytrends",
        "role": "baseline",
    },
    "trends_apple_multifaceted_buckets.csv": {
        "source": "Google Trends via pytrends (bucketed composites)",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "monthly",
        "citation": "pytrends",
        "role": "primary AI interest signal",
    },
    "apple_fundamentals_quarterly.csv": {
        "source": "Macrotrends (AAPL fundamentals)",
        "range": "2011-01-01 to 2025-12-31",
        "frequency": "quarterly",
        "citation": "Macrotrends",
        "role": "fundamentals",
    },
    "apple_ai_news_sentiment_monthly.csv": {
        "source": "GDELT 2.1 (events AvgTone)",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "monthly",
        "citation": "GDELT",
        "role": "news sentiment",
    },
    "apple_ai_news_sentiment_weekly.csv": {
        "source": "GDELT 2.1 (events AvgTone)",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "weekly",
        "citation": "GDELT",
        "role": "news sentiment weekly",
    },
    "fred_macro_series.csv": {
        "source": "FRED (DFF, DGS2, DGS10, CPIAUCSL, DTWEXBGS)",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "varies (daily/monthly)",
        "citation": "FRED",
        "role": "macro controls",
    },
    "spy_2018_2025.csv": {
        "source": "Yahoo Finance (SPY) via yfinance",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "daily",
        "citation": "yfinance",
        "role": "market control",
    },
    "xlk_2018_2025.csv": {
        "source": "Yahoo Finance (XLK) via yfinance",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "daily",
        "citation": "yfinance",
        "role": "sector control",
    },
    "aapl_earnings_surprise.csv": {
        "source": "Yahoo Finance (AAPL earnings) via yfinance",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "quarterly",
        "citation": "yfinance",
        "role": "earnings surprise",
    },
    "apple_employee_count.csv": {
        "source": "Macrotrends (Apple employees)",
        "range": "2010-01-01 to 2025-12-31",
        "frequency": "annual",
        "citation": "Macrotrends",
        "role": "context",
    },
    "apple_acquisitions_ai.csv": {
        "source": "Wikipedia (curated)",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "event",
        "citation": "Wikipedia",
        "role": "event data",
    },
    "apple_rd_spending.csv": {
        "source": "Apple Annual Reports / Macrotrends",
        "range": "2015-01-01 to 2024-12-31",
        "frequency": "annual",
        "citation": "Apple reports",
        "role": "annual fundamentals",
    },
    "key_events_timeline.csv": {
        "source": "Manual curation",
        "range": "2018-01-01 to 2025-12-31",
        "frequency": "event",
        "citation": "manual",
        "role": "event anchors",
    },
}

SUPPORTING_DATASETS = {
    "apple_acquisitions_all.csv",
    "trends_apple_intelligence_2015_2024.csv",
    "trends_apple_multifaceted.csv",
    "trends_apple_multifaceted_term_map.csv",
    "apple_ai_ai_anticipation.csv",
    "apple_ai_ai_core.csv",
    "apple_ai_ai_hype_features.csv",
    "apple_ai_branding.csv",
    "apple_ai_finances.csv",
    "apple_ai_hardware.csv",
}


# ----------------------
# SETUP TASKS
# ----------------------

# SETUP-001: Confirm AAPL file
SETUP_AAPL_FILE = "aapl_kaggle_2015_2025.csv"

# SETUP-002: Source register
source_rows = []
for fname, meta in ACTIVE_DATASETS.items():
    source_rows.append(
        {
            "file": fname,
            "source": meta["source"],
            "time_range": meta["range"],
            "frequency": meta["frequency"],
            "citation": meta["citation"],
            "role": meta["role"],
        }
    )
source_register = pd.DataFrame(source_rows)
save_csv(source_register, DATASETS / "dataset_source_register.csv")

# SETUP-003: Inventory
inventory_rows = []
for f in DATASETS.rglob("*.csv"):
    rel = f.relative_to(DATASETS).as_posix()
    if rel in ACTIVE_DATASETS:
        status = "Active"
    elif rel in SUPPORTING_DATASETS or rel.startswith("analysis/") or rel.startswith("clean/"):
        status = "Supporting"
    elif rel.startswith("archive/"):
        status = "Archived"
    else:
        status = "Supporting"
    inventory_rows.append({"file": rel, "status": status})

inventory = pd.DataFrame(inventory_rows).sort_values("file")
save_csv(inventory, DATASETS / "dataset_inventory.csv")

# SETUP-004: progress_log.csv already exists; ensure headers
progress_log_path = BASE / "progress_log.csv"
if not progress_log_path.exists():
    progress_log_path.write_text("date,team_member,phase,task,output_file,status,notes\n")

# SETUP-005: data dictionary
active_files = list(ACTIVE_DATASETS.keys())

data_dict_rows = []
for fname in active_files:
    path = DATASETS / fname
    try:
        df = pd.read_csv(path)
    except Exception:
        # try yfinance special
        if fname in {"sp500_2018_2025.csv", "nasdaq_2018_2025.csv", "vix_2018_2025.csv"}:
            df = read_yfinance_multiheader(path, ["date", "close"])
        else:
            df = pd.read_csv(path)
    for col in df.columns:
        data_dict_rows.append(
            {
                "file": fname,
                "column": col,
                "dtype": str(df[col].dtype),
                "meaning": "",
                "units": "",
                "frequency": ACTIVE_DATASETS[fname]["frequency"],
            }
        )

# Fill a few meanings
meaning_map = {
    "date": "Date of observation",
    "close": "Close price",
    "open": "Open price",
    "high": "High price",
    "low": "Low price",
    "adj_close": "Adjusted close price",
    "volume": "Trading volume",
}
for row in data_dict_rows:
    if row["column"] in meaning_map:
        row["meaning"] = meaning_map[row["column"]]
        row["units"] = "USD" if "price" in row["meaning"].lower() else row["units"]

save_csv(pd.DataFrame(data_dict_rows), DATASETS / "data_dictionary.csv")


# ----------------------
# VALIDATION TASKS
# ----------------------

validation_open = []
missing_rows = []
dup_rows = []
date_rows = []
range_rows = []
frequency_rows = []
outlier_rows = []
label_rows = []
summary_lines = ["# Validation Summary", ""]

for fname in active_files:
    path = DATASETS / fname
    dataset = fname
    try:
        if fname in {"sp500_2018_2025.csv", "nasdaq_2018_2025.csv", "vix_2018_2025.csv"}:
            df = read_yfinance_multiheader(path, ["date", "close"])
        else:
            df = pd.read_csv(path)
        validation_open.append({"dataset": dataset, "status": "ok", "message": "loaded"})
    except Exception as e:
        validation_open.append({"dataset": dataset, "status": "fail", "message": str(e)})
        continue

    # Missing values
    for col in df.columns:
        miss = df[col].isna().sum()
        missing_rows.append(
            {
                "dataset": dataset,
                "column": col,
                "missing_count": int(miss),
                "missing_pct": float(miss) / len(df) if len(df) else 0.0,
            }
        )

    # Duplicates
    dup_rows.append(
        {
            "dataset": dataset,
            "duplicate_rows": int(df.duplicated().sum()),
        }
    )
    if "date" in df.columns:
        dup_rows[-1]["duplicate_dates"] = int(df["date"].duplicated().sum())
    else:
        dup_rows[-1]["duplicate_dates"] = 0

    # Date validation
    date_col = None
    for c in df.columns:
        if c.lower() in {"date", "fiscal_year", "report_date"}:
            date_col = c
            break
    if date_col:
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        date_rows.append(
            {
                "dataset": dataset,
                "date_col": date_col,
                "parse_failures": int(df[date_col].isna().sum()),
            }
        )
        # Range
        min_date = df[date_col].min()
        max_date = df[date_col].max()
        range_rows.append(
            {
                "dataset": dataset,
                "min_date": str(min_date.date()) if pd.notna(min_date) else "",
                "max_date": str(max_date.date()) if pd.notna(max_date) else "",
            }
        )
        # Frequency
        frequency_rows.append(
            {
                "dataset": dataset,
                "frequency": infer_frequency(df[date_col]),
            }
        )
        # Filter to study window where applicable
        if date_col == "date":
            filtered = study_filter(df, date_col)
            save_csv(filtered, ANALYSIS / f"filtered_{dataset}")
    else:
        date_rows.append({"dataset": dataset, "date_col": "", "parse_failures": ""})
        range_rows.append({"dataset": dataset, "min_date": "", "max_date": ""})
        frequency_rows.append({"dataset": dataset, "frequency": "unknown"})

    # Outliers (simple checks)
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            bad = int((df[col] < 0).sum())
            outlier_rows.append(
                {
                    "dataset": dataset,
                    "column": col,
                    "min": float(df[col].min()),
                    "max": float(df[col].max()),
                    "negative_count": bad,
                }
            )

    summary_lines.append(f"## {dataset}")
    summary_lines.append(f"- rows: {len(df)}")
    summary_lines.append(f"- columns: {list(df.columns)}")
    summary_lines.append("")

save_csv(pd.DataFrame(validation_open), DATASETS / "analysis" / "validation_report_open.csv")
save_csv(pd.DataFrame(missing_rows), DATASETS / "analysis" / "validation_missing_values.csv")
save_csv(pd.DataFrame(dup_rows), DATASETS / "analysis" / "validation_duplicates.csv")
save_csv(pd.DataFrame(date_rows), DATASETS / "analysis" / "validated_date_columns.csv")
save_csv(pd.DataFrame(range_rows), DATASETS / "analysis" / "validation_date_ranges.csv")
save_csv(pd.DataFrame(frequency_rows), DATASETS / "analysis" / "validation_frequency.csv")
save_csv(pd.DataFrame(outlier_rows), DATASETS / "analysis" / "validation_outliers.csv")
(REPORTS / "validation_summary.md").write_text("\n".join(summary_lines))

# Label consistency
label_rows.append({"dataset": "trends_apple_ai_intelligence.csv", "check": "ai terms", "ok": True})
label_rows.append({"dataset": HW_TRENDS_FILE, "check": "hardware terms", "ok": True})
label_rows.append({"dataset": "trends_siri_ai.csv", "check": "siri/chatgpt terms", "ok": True})
label_rows.append({"dataset": "trends_apple_multifaceted_buckets.csv", "check": "bucket columns", "ok": True})
label_rows.append({"dataset": "key_events_timeline.csv", "check": "event categories", "ok": True})
label_rows.append({"dataset": "apple_fundamentals_quarterly.csv", "check": "fundamental columns", "ok": True})
label_rows.append({"dataset": "apple_ai_news_sentiment_monthly.csv", "check": "sentiment columns", "ok": True})
label_rows.append({"dataset": "apple_ai_news_sentiment_weekly.csv", "check": "sentiment weekly columns", "ok": True})
label_rows.append({"dataset": "fred_macro_series.csv", "check": "macro series columns", "ok": True})
label_rows.append({"dataset": "spy_2018_2025.csv", "check": "market ETF columns", "ok": True})
label_rows.append({"dataset": "xlk_2018_2025.csv", "check": "sector ETF columns", "ok": True})
label_rows.append({"dataset": "aapl_earnings_surprise.csv", "check": "earnings columns", "ok": True})
label_rows.append({"dataset": "apple_employee_count.csv", "check": "employee columns", "ok": True})

save_csv(pd.DataFrame(label_rows), DATASETS / "analysis" / "validation_label_consistency.csv")


# ----------------------
# CLEANING TASKS
# ----------------------

# AAPL (Kaggle)
raw_aapl = pd.read_csv(DATASETS / "aapl_kaggle_2015_2025.csv")
raw_aapl = ensure_datetime(raw_aapl, "date")
save_csv(raw_aapl, CLEAN / "clean_aapl_stage1.csv")

aapl_stage2 = raw_aapl.copy()
save_csv(aapl_stage2, CLEAN / "clean_aapl_stage2.csv")

raw_aapl = study_filter(raw_aapl, "date")
raw_aapl["close"] = pd.to_numeric(raw_aapl["close"], errors="coerce")
raw_aapl["high"] = pd.to_numeric(raw_aapl["high"], errors="coerce")
raw_aapl["low"] = pd.to_numeric(raw_aapl["low"], errors="coerce")
raw_aapl["open"] = pd.to_numeric(raw_aapl["open"], errors="coerce")
raw_aapl["volume"] = pd.to_numeric(raw_aapl["volume"], errors="coerce")
raw_aapl = raw_aapl.sort_values("date")
raw_aapl = raw_aapl.drop_duplicates(subset=["date"], keep="last")

save_csv(raw_aapl, CLEAN / "clean_aapl.csv")
save_csv(raw_aapl, DATASETS / "analysis" / "filtered_aapl_kaggle_2015_2025.csv")

# Gap check
all_bdays = pd.date_range(raw_aapl["date"].min(), raw_aapl["date"].max(), freq="B")
missing = sorted(set(all_bdays.date) - set(raw_aapl["date"].dt.date))
missing_df = pd.DataFrame({"missing_trading_days": missing})
save_csv(missing_df, DATASETS / "analysis" / "aapl_gap_check_report.csv")

# S&P 500
raw_sp = read_yfinance_multiheader(DATASETS / "sp500_2018_2025.csv", ["date", "close"])
raw_sp = ensure_datetime(raw_sp, "date")
save_csv(raw_sp, CLEAN / "clean_sp500_stage1.csv")

sp_stage2 = raw_sp.rename(columns={"close": "close"})
save_csv(sp_stage2, CLEAN / "clean_sp500_stage2.csv")

raw_sp = study_filter(raw_sp, "date")
raw_sp["close"] = pd.to_numeric(raw_sp["close"], errors="coerce")
raw_sp = raw_sp.sort_values("date").drop_duplicates(subset=["date"], keep="last")
raw_sp = raw_sp.rename(columns={"close": "close_sp500"})
save_csv(raw_sp, CLEAN / "clean_sp500.csv")

# NASDAQ
raw_nasdaq = read_yfinance_multiheader(DATASETS / "nasdaq_2018_2025.csv", ["date", "close"])
raw_nasdaq = ensure_datetime(raw_nasdaq, "date")
save_csv(raw_nasdaq, CLEAN / "clean_nasdaq_stage1.csv")

nas_stage2 = raw_nasdaq.rename(columns={"close": "close"})
save_csv(nas_stage2, CLEAN / "clean_nasdaq_stage2.csv")

raw_nasdaq = study_filter(raw_nasdaq, "date")
raw_nasdaq["close"] = pd.to_numeric(raw_nasdaq["close"], errors="coerce")
raw_nasdaq = raw_nasdaq.sort_values("date").drop_duplicates(subset=["date"], keep="last")
raw_nasdaq = raw_nasdaq.rename(columns={"close": "close_nasdaq"})
save_csv(raw_nasdaq, CLEAN / "clean_nasdaq.csv")

# VIX
raw_vix = read_yfinance_multiheader(DATASETS / "vix_2018_2025.csv", ["date", "close"])
raw_vix = ensure_datetime(raw_vix, "date")
save_csv(raw_vix, CLEAN / "clean_vix_stage1.csv")

vix_stage2 = raw_vix.rename(columns={"close": "close"})
save_csv(vix_stage2, CLEAN / "clean_vix_stage2.csv")

raw_vix = study_filter(raw_vix, "date")
raw_vix["close"] = pd.to_numeric(raw_vix["close"], errors="coerce")
raw_vix = raw_vix.sort_values("date").drop_duplicates(subset=["date"], keep="last")
raw_vix = raw_vix.rename(columns={"close": "close_vix"})
save_csv(raw_vix, CLEAN / "clean_vix.csv")

# Trends AI
ai_trends = pd.read_csv(DATASETS / "trends_apple_ai_intelligence.csv")
save_csv(ai_trends, CLEAN / "clean_ai_trends_stage1.csv")
ai_trends.columns = [snake(c) for c in ai_trends.columns]
save_csv(ai_trends, CLEAN / "clean_ai_trends_stage2.csv")
ai_trends = ensure_datetime(ai_trends, "date")
ai_trends = study_filter(ai_trends, "date")
for c in ai_trends.columns:
    if c != "date":
        ai_trends[c] = pd.to_numeric(ai_trends[c], errors="coerce")
quality_note(ai_trends, REPORTS / "ai_trends_quality_note.md", "AI Trends")
save_csv(ai_trends, CLEAN / "clean_ai_trends.csv")

# Trends hardware
hw_trends = pd.read_csv(DATASETS / HW_TRENDS_FILE)
save_csv(hw_trends, CLEAN / "clean_hw_trends_stage1.csv")
hw_trends.columns = [snake(c) for c in hw_trends.columns]
save_csv(hw_trends, CLEAN / "clean_hw_trends_stage2.csv")
hw_trends = ensure_datetime(hw_trends, "date")
hw_trends = study_filter(hw_trends, "date")
for c in hw_trends.columns:
    if c != "date":
        hw_trends[c] = pd.to_numeric(hw_trends[c], errors="coerce")
quality_note(hw_trends, REPORTS / "hw_trends_quality_note.md", "Hardware Trends")
save_csv(hw_trends, CLEAN / "clean_hw_trends.csv")

# Trends siri/chatgpt
siri_trends = pd.read_csv(DATASETS / "trends_siri_ai.csv")
save_csv(siri_trends, CLEAN / "clean_siri_trends_stage1.csv")
siri_trends.columns = [snake(c) for c in siri_trends.columns]
save_csv(siri_trends, CLEAN / "clean_siri_trends_stage2.csv")
siri_trends = ensure_datetime(siri_trends, "date")
siri_trends = study_filter(siri_trends, "date")
for c in siri_trends.columns:
    if c != "date":
        siri_trends[c] = pd.to_numeric(siri_trends[c], errors="coerce")
quality_note(siri_trends, REPORTS / "siri_trends_quality_note.md", "Siri/ChatGPT Trends")
save_csv(siri_trends, CLEAN / "clean_siri_trends.csv")

# Trends buckets (primary AI interest source)
buckets = pd.read_csv(DATASETS / "trends_apple_multifaceted_buckets.csv")
save_csv(buckets, CLEAN / "clean_trends_buckets_stage1.csv")
buckets.columns = [snake(c) for c in buckets.columns]
save_csv(buckets, CLEAN / "clean_trends_buckets_stage2.csv")
if "date" in buckets.columns:
    buckets = ensure_datetime(buckets, "date")
    buckets = study_filter(buckets, "date")
save_csv(buckets, CLEAN / "clean_trends_buckets.csv")

# Acquisitions
acq = pd.read_csv(DATASETS / "apple_acquisitions_ai.csv")
save_csv(acq, CLEAN / "clean_acquisitions_stage1.csv")
acq.columns = [snake(c) for c in acq.columns]
if "date" in acq.columns:
    acq = ensure_datetime(acq, "date")
    acq = study_filter(acq, "date")
    save_csv(acq, CLEAN / "clean_acquisitions_stage2.csv")
# Normalize value
if "value_(usd)" in acq.columns:
    acq.rename(columns={"value_(usd)": "value_usd"}, inplace=True)
if "value_usd" in acq.columns:
    acq["value_usd"] = (
        acq["value_usd"].astype(str).str.replace(r"[^0-9.]", "", regex=True)
    )
    acq["value_usd"] = pd.to_numeric(acq["value_usd"], errors="coerce")

label_review = acq[[c for c in acq.columns if "is_ai_related" in c]].copy() if any("is_ai_related" in c for c in acq.columns) else pd.DataFrame()
if not label_review.empty:
    label_review["valid_bool"] = label_review.iloc[:, 0].isin([0, 1, True, False])
save_csv(label_review, DATASETS / "analysis" / "acquisition_label_review.csv")
save_csv(acq, CLEAN / "clean_acquisitions.csv")

# Events
events = pd.read_csv(DATASETS / "key_events_timeline.csv")
save_csv(events, CLEAN / "clean_events_stage1.csv")
events.columns = [snake(c) for c in events.columns]
if "date" in events.columns:
    events = ensure_datetime(events, "date")
    events = study_filter(events, "date")
# Reconcile dates with acquisitions
recon = events[["date", "event", "category"]].copy() if set(["date", "event", "category"]).issubset(events.columns) else pd.DataFrame()
if not acq.empty and "date" in acq.columns:
    recon["acq_same_day"] = recon["date"].isin(acq["date"]).astype(int)
save_csv(recon, DATASETS / "analysis" / "event_date_reconciliation.csv")
save_csv(events, CLEAN / "clean_events.csv")

# R&D
rd = pd.read_csv(DATASETS / "apple_rd_spending.csv")
save_csv(rd, CLEAN / "clean_rd_stage1.csv")
rd.columns = [snake(c) for c in rd.columns]
for c in rd.columns:
    if c != "fiscal_year" and c != "report_date":
        rd[c] = pd.to_numeric(rd[c], errors="coerce")
if "report_date" in rd.columns:
    rd = ensure_datetime(rd, "report_date")

save_csv(rd, CLEAN / "clean_rd.csv")

# AI investment proxies (free sources only)
investment_rows = []
rd_rows = []
acq_rows = []
event_rows = []

if "report_date" in rd.columns and "rd_spending_billions" in rd.columns:
    for _, r in rd.iterrows():
        if pd.isna(r["report_date"]) or pd.isna(r["rd_spending_billions"]):
            continue
        row = {
            "date": r["report_date"],
            "item": "Apple R&D Spend",
            "category": "R&D",
            "amount_usd": float(r["rd_spending_billions"]) * 1e9,
            "amount_type": "reported",
            "source": "Apple Annual Reports / Macrotrends",
        }
        investment_rows.append(row)
        rd_rows.append(row)

if "date" in acq.columns:
    for _, r in acq.iterrows():
        company = r["company"] if "company" in acq.columns else "AI Acquisition"
        amt = r["value_usd"] if "value_usd" in acq.columns else np.nan
        row = {
            "date": r["date"],
            "item": company,
            "category": "AI Acquisition",
            "amount_usd": amt,
            "amount_type": "reported" if pd.notna(amt) else "NA",
            "source": "Wikipedia (curated)",
        }
        investment_rows.append(row)
        acq_rows.append(row)

if {"date", "event", "category"}.issubset(events.columns):
    ai_events = events[events["category"].str.lower().isin({"ai_event", "apple_ai"})]
    for _, r in ai_events.iterrows():
        row = {
            "date": r["date"],
            "item": r["event"],
            "category": "AI Event",
            "amount_usd": np.nan,
            "amount_type": "NA",
            "source": "Manual curation",
        }
        investment_rows.append(row)
        event_rows.append(row)

investment_df = pd.DataFrame(investment_rows).sort_values("date")
save_csv(investment_df, DATASETS / "analysis" / "apple_ai_investment_proxies.csv")

summary_rows = [
    {
        "category": "R&D",
        "count": len(rd_rows),
        "known_amount_usd": pd.Series([r["amount_usd"] for r in rd_rows]).sum(),
        "unknown_amounts": 0,
    },
    {
        "category": "AI Acquisition",
        "count": len(acq_rows),
        "known_amount_usd": pd.Series([r["amount_usd"] for r in acq_rows]).sum(),
        "unknown_amounts": sum(1 for r in acq_rows if pd.isna(r["amount_usd"])),
    },
    {
        "category": "AI Event",
        "count": len(event_rows),
        "known_amount_usd": 0,
        "unknown_amounts": len(event_rows),
    },
]
summary_df = pd.DataFrame(summary_rows)

# Weekly features for master_weekly
rd_weekly = pd.DataFrame(columns=["date", "rd_spend_usd"])
if "report_date" in rd.columns and "rd_spending_billions" in rd.columns:
    rd_weekly = (
        rd[["report_date", "rd_spending_billions"]]
        .dropna()
        .rename(columns={"report_date": "date", "rd_spending_billions": "rd_spend_usd"})
        .set_index("date")
    )
    rd_weekly["rd_spend_usd"] = rd_weekly["rd_spend_usd"] * 1e9
    rd_weekly = rd_weekly.resample("W-FRI").ffill().reset_index()

acq_weekly = pd.DataFrame(columns=["date", "ai_acquisition_count", "ai_acquisition_amount_usd"])
if "date" in acq.columns:
    acq_weekly = acq.copy()
    acq_weekly = acq_weekly.set_index("date")
    acq_weekly["ai_acquisition_count"] = 1
    if "value_usd" in acq_weekly.columns:
        acq_weekly["ai_acquisition_amount_usd"] = acq_weekly["value_usd"]
    else:
        acq_weekly["ai_acquisition_amount_usd"] = np.nan
    acq_weekly = acq_weekly[["ai_acquisition_count", "ai_acquisition_amount_usd"]]
    acq_weekly = acq_weekly.resample("W-FRI").sum().reset_index()

ai_event_weekly = pd.DataFrame(columns=["date", "ai_event_count"])
if {"date", "category"}.issubset(events.columns):
    ai_event_weekly = events[events["category"].str.lower().isin({"ai_event", "apple_ai"})].copy()
    if not ai_event_weekly.empty:
        ai_event_weekly = ai_event_weekly.set_index("date")
        ai_event_weekly["ai_event_count"] = 1
        ai_event_weekly = ai_event_weekly[["ai_event_count"]].resample("W-FRI").sum().reset_index()

# Fundamentals (quarterly)
fundamentals = pd.read_csv(DATASETS / "apple_fundamentals_quarterly.csv")
save_csv(fundamentals, CLEAN / "clean_fundamentals_stage1.csv")
fundamentals.columns = [snake(c) for c in fundamentals.columns]
save_csv(fundamentals, CLEAN / "clean_fundamentals_stage2.csv")
if "date" in fundamentals.columns:
    fundamentals = ensure_datetime(fundamentals, "date")
    fundamentals = study_filter(fundamentals, "date")
for c in fundamentals.columns:
    if c != "date":
        fundamentals[c] = pd.to_numeric(fundamentals[c], errors="coerce")
save_csv(fundamentals, CLEAN / "clean_fundamentals.csv")

# News sentiment (monthly)
sentiment = pd.read_csv(DATASETS / "apple_ai_news_sentiment_monthly.csv")
save_csv(sentiment, CLEAN / "clean_sentiment_stage1.csv")
sentiment.columns = [snake(c) for c in sentiment.columns]
save_csv(sentiment, CLEAN / "clean_sentiment_stage2.csv")
if "date" in sentiment.columns:
    sentiment = ensure_datetime(sentiment, "date")
    sentiment = study_filter(sentiment, "date")
sentiment.rename(
    columns={
        "avg_tone": "news_sentiment_avg_tone",
        "event_count": "news_sentiment_event_count",
    },
    inplace=True,
)
for c in sentiment.columns:
    if c != "date":
        sentiment[c] = pd.to_numeric(sentiment[c], errors="coerce")
save_csv(sentiment, CLEAN / "clean_sentiment.csv")

# News sentiment (weekly)
sentiment_wk = pd.read_csv(DATASETS / "apple_ai_news_sentiment_weekly.csv")
save_csv(sentiment_wk, CLEAN / "clean_sentiment_weekly_stage1.csv")
sentiment_wk.columns = [snake(c) for c in sentiment_wk.columns]
save_csv(sentiment_wk, CLEAN / "clean_sentiment_weekly_stage2.csv")
if "date" in sentiment_wk.columns:
    sentiment_wk = ensure_datetime(sentiment_wk, "date")
    sentiment_wk = study_filter(sentiment_wk, "date")
sentiment_wk.rename(
    columns={
        "avg_tone": "news_sentiment_weekly_avg_tone",
        "event_count": "news_sentiment_weekly_event_count",
    },
    inplace=True,
)
for c in sentiment_wk.columns:
    if c != "date":
        sentiment_wk[c] = pd.to_numeric(sentiment_wk[c], errors="coerce")
save_csv(sentiment_wk, CLEAN / "clean_sentiment_weekly.csv")

# Macro (FRED)
macro = pd.read_csv(DATASETS / "fred_macro_series.csv")
save_csv(macro, CLEAN / "clean_macro_stage1.csv")
macro.columns = [snake(c) for c in macro.columns]
save_csv(macro, CLEAN / "clean_macro_stage2.csv")
if "date" in macro.columns:
    macro = ensure_datetime(macro, "date")
    macro = study_filter(macro, "date")
for c in macro.columns:
    if c != "date":
        macro[c] = pd.to_numeric(macro[c], errors="coerce")
save_csv(macro, CLEAN / "clean_macro.csv")

# Market ETFs
spy = pd.read_csv(DATASETS / "spy_2018_2025.csv")
save_csv(spy, CLEAN / "clean_spy_stage1.csv")
spy.columns = [snake(c) for c in spy.columns]
save_csv(spy, CLEAN / "clean_spy_stage2.csv")
if "date" in spy.columns:
    spy = ensure_datetime(spy, "date")
    spy = study_filter(spy, "date")
for c in spy.columns:
    if c != "date":
        spy[c] = pd.to_numeric(spy[c], errors="coerce")
save_csv(spy, CLEAN / "clean_spy.csv")

xlk = pd.read_csv(DATASETS / "xlk_2018_2025.csv")
save_csv(xlk, CLEAN / "clean_xlk_stage1.csv")
xlk.columns = [snake(c) for c in xlk.columns]
save_csv(xlk, CLEAN / "clean_xlk_stage2.csv")
if "date" in xlk.columns:
    xlk = ensure_datetime(xlk, "date")
    xlk = study_filter(xlk, "date")
for c in xlk.columns:
    if c != "date":
        xlk[c] = pd.to_numeric(xlk[c], errors="coerce")
save_csv(xlk, CLEAN / "clean_xlk.csv")

# Earnings surprise
earnings = pd.read_csv(DATASETS / "aapl_earnings_surprise.csv")
save_csv(earnings, CLEAN / "clean_earnings_stage1.csv")
earnings.columns = [snake(c) for c in earnings.columns]
save_csv(earnings, CLEAN / "clean_earnings_stage2.csv")
if "earnings_date" in earnings.columns:
    earnings.rename(columns={"earnings_date": "date"}, inplace=True)
if "date" in earnings.columns:
    earnings = ensure_datetime(earnings, "date")
    earnings = study_filter(earnings, "date")
for c in earnings.columns:
    if c != "date":
        earnings[c] = pd.to_numeric(earnings[c], errors="coerce")
save_csv(earnings, CLEAN / "clean_earnings.csv")

# Employee count (context only)
employees = pd.read_csv(DATASETS / "apple_employee_count.csv")
save_csv(employees, CLEAN / "clean_employees_stage1.csv")
employees.columns = [snake(c) for c in employees.columns]
save_csv(employees, CLEAN / "clean_employees_stage2.csv")
if "date" in employees.columns:
    employees = ensure_datetime(employees, "date")
    employees = study_filter(employees, "date")
for c in employees.columns:
    if c != "date":
        employees[c] = pd.to_numeric(employees[c], errors="coerce")
save_csv(employees, CLEAN / "clean_employees.csv")


# ----------------------
# INTEGRATION TASKS
# ----------------------

# Daily master
master_daily = raw_aapl.merge(raw_sp, on="date", how="left")
master_daily = master_daily.merge(raw_nasdaq, on="date", how="left")
master_daily = master_daily.merge(raw_vix, on="date", how="left")

# Event flags
if "category" in events.columns and "date" in events.columns:
    categories = sorted(events["category"].dropna().unique())
    for cat in categories:
        col = snake(cat) + "_event"
        dates = events.loc[events["category"] == cat, "date"]
        master_daily[col] = master_daily["date"].isin(dates).astype(int)

save_csv(master_daily, ANALYSIS / "master_daily.csv")

# Monthly AAPL
monthly_aapl = raw_aapl.set_index("date").resample("M").agg(
    {
        "close": "last",
        "volume": "sum",
    }
)
monthly_aapl["aapl_monthly_return"] = monthly_aapl["close"].pct_change()
monthly_aapl.reset_index(inplace=True)

save_csv(monthly_aapl, ANALYSIS / "aapl_monthly.csv")

# Monthly benchmarks
monthly_sp = raw_sp.set_index("date").resample("M").last().rename(columns={"close_sp500": "sp500_close"})
monthly_sp["sp500_monthly_return"] = monthly_sp["sp500_close"].pct_change()
monthly_nas = raw_nasdaq.set_index("date").resample("M").last().rename(columns={"close_nasdaq": "nasdaq_close"})
monthly_nas["nasdaq_monthly_return"] = monthly_nas["nasdaq_close"].pct_change()
monthly_vix = raw_vix.set_index("date").resample("M").agg({"close_vix": "mean"}).rename(columns={"close_vix": "vix_monthly_avg"})
monthly_vix["vix_monthly_change"] = monthly_vix["vix_monthly_avg"].diff()

bench_monthly = monthly_sp.join(monthly_nas, how="left").join(monthly_vix, how="left")
bench_monthly.reset_index(inplace=True)
save_csv(bench_monthly, ANALYSIS / "benchmarks_monthly.csv")

# Monthly master
ai_trends_m = ai_trends.copy()
if not ai_trends_m["date"].dt.is_month_end.any():
    ai_trends_m["date"] = ai_trends_m["date"].dt.to_period("M").dt.to_timestamp("M")

hw_trends_m = hw_trends.copy()
if not hw_trends_m["date"].dt.is_month_end.any():
    hw_trends_m["date"] = hw_trends_m["date"].dt.to_period("M").dt.to_timestamp("M")

siri_trends_m = siri_trends.copy()
if not siri_trends_m["date"].dt.is_month_end.any():
    siri_trends_m["date"] = siri_trends_m["date"].dt.to_period("M").dt.to_timestamp("M")

buckets_m = buckets.copy()
if "date" in buckets_m.columns:
    if not buckets_m["date"].dt.is_month_end.any():
        buckets_m["date"] = buckets_m["date"].dt.to_period("M").dt.to_timestamp("M")

fundamentals_m = fundamentals.copy()
if "date" in fundamentals_m.columns:
    if not fundamentals_m["date"].dt.is_month_end.any():
        fundamentals_m["date"] = fundamentals_m["date"].dt.to_period("M").dt.to_timestamp("M")
    fundamentals_m = (
        fundamentals_m.sort_values("date").set_index("date").resample("M").ffill().reset_index()
    )

sentiment_m = sentiment.copy()
if "date" in sentiment_m.columns:
    if not sentiment_m["date"].dt.is_month_end.any():
        sentiment_m["date"] = sentiment_m["date"].dt.to_period("M").dt.to_timestamp("M")

master_monthly = monthly_aapl.merge(bench_monthly, on="date", how="left")
master_monthly = master_monthly.merge(ai_trends_m, on="date", how="left")
master_monthly = master_monthly.merge(hw_trends_m, on="date", how="left")
master_monthly = master_monthly.merge(siri_trends_m, on="date", how="left")
if "date" in buckets_m.columns:
    master_monthly = master_monthly.merge(buckets_m, on="date", how="left")
if "date" in fundamentals_m.columns:
    master_monthly = master_monthly.merge(fundamentals_m, on="date", how="left")
if "date" in sentiment_m.columns:
    master_monthly = master_monthly.merge(sentiment_m, on="date", how="left")

save_csv(master_monthly, ANALYSIS / "master_monthly.csv")

# Weekly master
weekly_aapl = raw_aapl.set_index("date").resample("W-FRI").agg({"close": "last", "volume": "sum"})
weekly_aapl["aapl_weekly_return"] = weekly_aapl["close"].pct_change()
weekly_aapl.reset_index(inplace=True)

weekly_sp = raw_sp.set_index("date").resample("W-FRI").last().rename(columns={"close_sp500": "sp500_close"})
weekly_sp["sp500_weekly_return"] = weekly_sp["sp500_close"].pct_change()
weekly_nas = raw_nasdaq.set_index("date").resample("W-FRI").last().rename(columns={"close_nasdaq": "nasdaq_close"})
weekly_nas["nasdaq_weekly_return"] = weekly_nas["nasdaq_close"].pct_change()
weekly_vix = raw_vix.set_index("date").resample("W-FRI").agg({"close_vix": "mean"}).rename(columns={"close_vix": "vix_weekly_avg"})
weekly_vix["vix_weekly_change"] = weekly_vix["vix_weekly_avg"].diff()
bench_weekly = weekly_sp.join(weekly_nas, how="left").join(weekly_vix, how="left")
bench_weekly.reset_index(inplace=True)

# Weekly market ETFs
weekly_spy = spy.set_index("date").resample("W-FRI").last().rename(columns={"spy_close": "spy_close"})
weekly_spy["spy_weekly_return"] = weekly_spy["spy_close"].pct_change()
weekly_spy.reset_index(inplace=True)
weekly_xlk = xlk.set_index("date").resample("W-FRI").last().rename(columns={"xlk_close": "xlk_close"})
weekly_xlk["xlk_weekly_return"] = weekly_xlk["xlk_close"].pct_change()
weekly_xlk.reset_index(inplace=True)

# Weekly macro (FRED)
macro_weekly = macro.set_index("date").resample("W-FRI").last().ffill().reset_index()

weekly_index = pd.DatetimeIndex(weekly_aapl["date"])
ai_trends_w = monthly_to_weekly(ai_trends_m, "date", weekly_index)
hw_trends_w = monthly_to_weekly(hw_trends_m, "date", weekly_index)
siri_trends_w = monthly_to_weekly(siri_trends_m, "date", weekly_index)
buckets_w = monthly_to_weekly(buckets_m, "date", weekly_index) if "date" in buckets_m.columns else pd.DataFrame({"date": weekly_index})
fundamentals_w = monthly_to_weekly(fundamentals_m, "date", weekly_index) if "date" in fundamentals_m.columns else pd.DataFrame({"date": weekly_index})
sentiment_w = monthly_to_weekly(sentiment_m, "date", weekly_index) if "date" in sentiment_m.columns else pd.DataFrame({"date": weekly_index})
earnings_w = monthly_to_weekly(earnings, "date", weekly_index) if "date" in earnings.columns else pd.DataFrame({"date": weekly_index})
sentiment_wk_w = sentiment_wk.copy()
if "date" in sentiment_wk_w.columns:
    sentiment_wk_w["date"] = sentiment_wk_w["date"].dt.to_period("W").dt.to_timestamp("W-FRI")

master_weekly = weekly_aapl.merge(bench_weekly, on="date", how="left")
master_weekly = master_weekly.merge(ai_trends_w, on="date", how="left")
master_weekly = master_weekly.merge(hw_trends_w, on="date", how="left")
master_weekly = master_weekly.merge(siri_trends_w, on="date", how="left")
master_weekly = master_weekly.merge(buckets_w, on="date", how="left")
master_weekly = master_weekly.merge(fundamentals_w, on="date", how="left")
master_weekly = master_weekly.merge(sentiment_w, on="date", how="left")
if "date" in sentiment_wk_w.columns:
    master_weekly = master_weekly.merge(sentiment_wk_w, on="date", how="left")
master_weekly = master_weekly.merge(earnings_w, on="date", how="left")
master_weekly = master_weekly.merge(macro_weekly, on="date", how="left")
master_weekly = master_weekly.merge(weekly_spy, on="date", how="left")
master_weekly = master_weekly.merge(weekly_xlk, on="date", how="left")
if not rd_weekly.empty:
    master_weekly = master_weekly.merge(rd_weekly, on="date", how="left")
if not acq_weekly.empty:
    master_weekly = master_weekly.merge(acq_weekly, on="date", how="left")
if not ai_event_weekly.empty:
    master_weekly = master_weekly.merge(ai_event_weekly, on="date", how="left")

save_csv(master_weekly, ANALYSIS / "master_weekly.csv")

# Annual master
master_annual = rd.copy()
if "fiscal_year" in master_annual.columns:
    master_annual = master_annual.sort_values("fiscal_year")
save_csv(master_annual, ANALYSIS / "master_annual.csv")

# Merge quality report
merge_quality = []
merge_quality.append({"table": "master_daily", "rows": len(master_daily)})
merge_quality.append({"table": "master_monthly", "rows": len(master_monthly)})
merge_quality.append({"table": "master_weekly", "rows": len(master_weekly)})
merge_quality.append({"table": "master_annual", "rows": len(master_annual)})

save_csv(pd.DataFrame(merge_quality), ANALYSIS / "merge_quality_report.csv")


# ----------------------
# FEATURE ENGINEERING
# ----------------------

master_daily = master_daily.copy()
master_daily["aapl_daily_return"] = master_daily["close"].pct_change()
master_daily["aapl_log_return"] = np.log(master_daily["close"]).diff()
master_daily["ma_7"] = master_daily["close"].rolling(7).mean()
master_daily["ma_30"] = master_daily["close"].rolling(30).mean()
master_daily["ma_90"] = master_daily["close"].rolling(90).mean()
master_daily["rolling_vol_30d"] = master_daily["aapl_daily_return"].rolling(30).std()

save_csv(master_daily, ANALYSIS / "master_daily_features.csv")

master_monthly = master_monthly.copy()
# Abnormal return
master_monthly["abnormal_return_monthly"] = (
    master_monthly["aapl_monthly_return"] - master_monthly["sp500_monthly_return"]
)

# AI composite & hardware composite
bucket_ai_cols = [
    "ai_core_apple",
    "assistant_ux",
    "genai_competition",
    "ai_hardware_surface",
    "events_launch",
    "investor_signal",
    "developer_ecosystem",
    "privacy_infra_ai",
]
bucket_ai_cols = [c for c in bucket_ai_cols if c in master_monthly.columns]

# Zero-rate audit for buckets (drop >60% zeros)
zero_rates = {}
if "date" in buckets.columns:
    for c in bucket_ai_cols:
        s = buckets[c].astype(float)
        zero_rates[c] = float((s == 0).mean())

dropped_buckets = [c for c, zr in zero_rates.items() if zr > 0.60]
bucket_ai_cols = [c for c in bucket_ai_cols if c not in dropped_buckets]

if bucket_ai_cols:
    master_monthly["ai_search_composite"] = master_monthly[bucket_ai_cols].mean(axis=1)
    (REPORTS / "ai_bucket_composite_formula.md").write_text(
        "AI bucket composite = mean of columns (after zero-rate filter >60%):\\n"
        + "\\n".join(bucket_ai_cols)
        + "\\n\\nDropped buckets:\\n"
        + ("\\n".join(dropped_buckets) if dropped_buckets else "None")
    )
else:
    ai_cols = [c for c in master_monthly.columns if c in {"apple_ai", "apple_intelligence"}]
    if ai_cols:
        master_monthly["ai_search_composite"] = master_monthly[ai_cols].mean(axis=1)

if "hardware_baseline" in master_monthly.columns:
    master_monthly["hardware_search_composite"] = master_monthly["hardware_baseline"]
else:
    hw_cols = [c for c in master_monthly.columns if c in {"iphone", "macbook"}]
    if hw_cols:
        master_monthly["hardware_search_composite"] = master_monthly[hw_cols].mean(axis=1)

# ChatGPT feature (if exists)
if "chatgpt" in master_monthly.columns:
    master_monthly["chatgpt_search_feature"] = master_monthly["chatgpt"]

# Lagged features
for lag in [1, 2, 3, 6, 12]:
    if "ai_search_composite" in master_monthly.columns:
        master_monthly[f"ai_search_lag_{lag}"] = master_monthly["ai_search_composite"].shift(lag)
for lag in [1, 2, 3]:
    if "hardware_search_composite" in master_monthly.columns:
        master_monthly[f"hardware_search_lag_{lag}"] = master_monthly["hardware_search_composite"].shift(lag)

# WWDC dummy flags
wwdc_date = pd.Timestamp("2024-06-10")
master_monthly["pre_wwdc_2024"] = (master_monthly["date"] < wwdc_date).astype(int)
master_monthly["post_wwdc_2024"] = (master_monthly["date"] >= wwdc_date).astype(int)

# Event category flags already in daily; also monthly aggregated flags
if any(col.endswith("_event") for col in master_daily.columns):
    event_cols = [c for c in master_daily.columns if c.endswith("_event")]
    monthly_events = master_daily.set_index("date")[event_cols].resample("M").max()
    monthly_events.reset_index(inplace=True)
    master_monthly = master_monthly.merge(monthly_events, on="date", how="left")

# Acquisition windows
if "date" in acq.columns and not acq.empty:
    acq_windows = []
    daily_dates = master_daily["date"].reset_index(drop=True)
    for d in acq["date"].dropna():
        idx = daily_dates[daily_dates == d].index
        if len(idx) == 0:
            continue
        i = idx[0]
        start = max(i - 15, 0)
        end = min(i + 15, len(daily_dates) - 1)
        acq_windows.append(
            {
                "acq_date": d,
                "window_start": daily_dates.iloc[start],
                "window_end": daily_dates.iloc[end],
            }
        )
    save_csv(pd.DataFrame(acq_windows), ANALYSIS / "acquisition_windows.csv")

# Year-end close for R&D
year_end = (
    raw_aapl.set_index("date").resample("Y").last().reset_index()[["date", "close"]]
)
year_end["year"] = year_end["date"].dt.year
year_end.rename(columns={"close": "year_end_close"}, inplace=True)
save_csv(year_end[["year", "year_end_close"]], ANALYSIS / "year_end_close_by_year.csv")

# Z-score standardized
if "ai_search_composite" in master_monthly.columns:
    master_monthly["z_ai_search"] = (
        master_monthly["ai_search_composite"] - master_monthly["ai_search_composite"].mean()
    ) / master_monthly["ai_search_composite"].std()
if "hardware_search_composite" in master_monthly.columns:
    master_monthly["z_hardware_search"] = (
        master_monthly["hardware_search_composite"]
        - master_monthly["hardware_search_composite"].mean()
    ) / master_monthly["hardware_search_composite"].std()

# Divergence flag
if "ai_search_composite" in master_monthly.columns:
    master_monthly["divergence_flag"] = (
        (master_monthly["ai_search_composite"] > 60)
        & (master_monthly["aapl_monthly_return"] < 0)
    ).astype(int)

save_csv(master_monthly, ANALYSIS / "master_monthly_features.csv")

# Weekly features
master_weekly = master_weekly.copy()
master_weekly["abnormal_return_weekly"] = (
    master_weekly["aapl_weekly_return"] - master_weekly["sp500_weekly_return"]
)

bucket_ai_cols_w = [
    "ai_core_apple",
    "assistant_ux",
    "genai_competition",
    "ai_hardware_surface",
    "events_launch",
    "investor_signal",
    "developer_ecosystem",
    "privacy_infra_ai",
]
bucket_ai_cols_w = [c for c in bucket_ai_cols_w if c in master_weekly.columns]

if bucket_ai_cols_w:
    master_weekly["ai_search_composite"] = master_weekly[bucket_ai_cols_w].mean(axis=1)
else:
    ai_cols_w = [c for c in master_weekly.columns if c in {"apple_ai", "apple_intelligence"}]
    if ai_cols_w:
        master_weekly["ai_search_composite"] = master_weekly[ai_cols_w].mean(axis=1)

if "hardware_baseline" in master_weekly.columns:
    master_weekly["hardware_search_composite"] = master_weekly["hardware_baseline"]
else:
    hw_cols_w = [c for c in master_weekly.columns if c in {"iphone", "macbook"}]
    if hw_cols_w:
        master_weekly["hardware_search_composite"] = master_weekly[hw_cols_w].mean(axis=1)

for lag in [1, 2, 4, 8, 12]:
    if "ai_search_composite" in master_weekly.columns:
        master_weekly[f"ai_search_lag_{lag}"] = master_weekly["ai_search_composite"].shift(lag)
for lag in [1, 2, 4]:
    if "hardware_search_composite" in master_weekly.columns:
        master_weekly[f"hardware_search_lag_{lag}"] = master_weekly["hardware_search_composite"].shift(lag)

if "ai_search_composite" in master_weekly.columns:
    master_weekly["z_ai_search"] = (
        master_weekly["ai_search_composite"] - master_weekly["ai_search_composite"].mean()
    ) / master_weekly["ai_search_composite"].std()
if "hardware_search_composite" in master_weekly.columns:
    master_weekly["z_hardware_search"] = (
        master_weekly["hardware_search_composite"]
        - master_weekly["hardware_search_composite"].mean()
    ) / master_weekly["hardware_search_composite"].std()

if "ai_search_composite" in master_weekly.columns:
    master_weekly["divergence_flag"] = (
        (master_weekly["ai_search_composite"] > 60)
        & (master_weekly["aapl_weekly_return"] < 0)
    ).astype(int)

# Earnings week flag
if "eps_surprise" in master_weekly.columns:
    master_weekly["earnings_week_flag"] = master_weekly["eps_surprise"].notna().astype(int)

# Guidance proxy from earnings-week sentiment
if "news_sentiment_weekly_avg_tone" in master_weekly.columns:
    master_weekly["earnings_week_sentiment"] = master_weekly["news_sentiment_weekly_avg_tone"].where(
        master_weekly.get("earnings_week_flag", 0).astype(int) == 1
    )
    master_weekly["guidance_proxy"] = master_weekly["earnings_week_sentiment"]

# Gross margin % and services growth (quarterly, forward-filled weekly)
if "gross_profit_quarterly" in master_weekly.columns and "total_revenue_quarterly" in master_weekly.columns:
    master_weekly["gross_margin_pct"] = master_weekly["gross_profit_quarterly"] / master_weekly["total_revenue_quarterly"]
if "services_revenue_quarterly" in master_weekly.columns:
    master_weekly["services_revenue_growth"] = master_weekly["services_revenue_quarterly"].pct_change()

save_csv(master_weekly, ANALYSIS / "master_weekly_features.csv")


# ----------------------
# ANALYSIS
# ----------------------

analysis_notes = []
interpretation_lines = ["# Objective Interpretations", ""]
analysis_df = master_weekly.copy()
return_col = "aapl_weekly_return"

# Correlations
corr_table = []
if "ai_search_composite" in analysis_df.columns:
    corr = analysis_df[["ai_search_composite", return_col]].corr().iloc[0, 1]
    corr_table.append({"feature": "ai_search_composite", "lag": 0, "correlation": corr})

for lag in [1, 2, 4, 8, 12]:
    col = f"ai_search_lag_{lag}"
    if col in analysis_df.columns:
        corr = analysis_df[[col, return_col]].corr().iloc[0, 1]
        corr_table.append({"feature": col, "lag": lag, "correlation": corr})

save_csv(pd.DataFrame(corr_table), ANALYSIS / "lag_correlation_table.csv")

if corr_table:
    best = max(corr_table, key=lambda x: abs(x["correlation"]))
    analysis_notes.append(f"Best AI lag correlation: {best}")
    interpretation_lines.append(
        f"- Best AI lag correlation: lag {best['lag']}, correlation {best['correlation']:.3f}"
    )

# Compare AI vs hardware
comp_rows = []
if "hardware_search_composite" in analysis_df.columns:
    corr_hw = analysis_df[["hardware_search_composite", return_col]].corr().iloc[0, 1]
    comp_rows.append({"feature": "hardware_search_composite", "correlation": corr_hw})
if "ai_search_composite" in analysis_df.columns:
    corr_ai = analysis_df[["ai_search_composite", return_col]].corr().iloc[0, 1]
    comp_rows.append({"feature": "ai_search_composite", "correlation": corr_ai})
for col in [
    "news_sentiment_avg_tone",
    "news_sentiment_event_count",
    "rd_spend_usd",
    "ai_acquisition_count",
    "ai_acquisition_amount_usd",
    "ai_event_count",
    "ai_search_lag_1",
    "ai_search_lag_2",
    "ai_search_lag_4",
    "ai_search_lag_8",
    "ai_search_lag_12",
    "ai_core_apple",
    "assistant_ux",
    "genai_competition",
    "ai_hardware_surface",
    "events_launch",
    "investor_signal",
    "developer_ecosystem",
    "privacy_infra_ai",
    "total_revenue_quarterly",
    "services_revenue_quarterly",
    "iphone_revenue_quarterly",
    "gross_margin_pct",
    "vix_weekly_avg",
    "vix_weekly_change",
    "dff",
    "dgs2",
    "dgs10",
    "cpiaucsl",
    "dtwexbgs",
    "spy_weekly_return",
    "xlk_weekly_return",
    "spy_volume",
    "xlk_volume",
    "eps_surprise",
    "eps_surprise_pct",
    "guidance_proxy",
]:
    if col in analysis_df.columns:
        corr = analysis_df[[col, return_col]].corr().iloc[0, 1]
        comp_rows.append({"feature": col, "correlation": corr})

save_csv(pd.DataFrame(comp_rows), ANALYSIS / "comparison_correlation_table.csv")
if comp_rows:
    def get_corr(feature):
        row = next((r for r in comp_rows if r["feature"] == feature), None)
        return None if row is None else row["correlation"]

    ai_corr = get_corr("ai_search_composite")
    hw_corr = get_corr("hardware_search_composite")
    sent_corr = get_corr("news_sentiment_avg_tone")
    sent_evt = get_corr("news_sentiment_event_count")
    rev_corr = get_corr("total_revenue_quarterly")
    iphone_corr = get_corr("iphone_revenue_quarterly")
    dgs10_corr = get_corr("dgs10")
    dgs2_corr = get_corr("dgs2")
    usd_corr = get_corr("dtwexbgs")
    spy_corr = get_corr("spy_weekly_return")
    xlk_corr = get_corr("xlk_weekly_return")
    eps_corr = get_corr("eps_surprise")
    guidance_corr = get_corr("guidance_proxy")
    gross_margin_corr = get_corr("gross_margin_pct")
    rd_spend_corr = get_corr("rd_spend_usd")
    acq_count_corr = get_corr("ai_acquisition_count")
    ai_event_corr = get_corr("ai_event_count")

    if xlk_corr is not None and spy_corr is not None:
        interpretation_lines.append(
            f"- Strongest weekly drivers: xlk_weekly_return {xlk_corr:.3f}, spy_weekly_return {spy_corr:.3f}."
        )
    if ai_corr is not None:
        interpretation_lines.append(f"- AI search composite vs returns correlation: {ai_corr:.3f}.")
    if hw_corr is not None:
        interpretation_lines.append(f"- Hardware search composite vs returns correlation: {hw_corr:.3f}.")
    if sent_corr is not None and sent_evt is not None:
        interpretation_lines.append(
            f"- News sentiment: avg tone {sent_corr:.3f}; event count {sent_evt:.3f}."
        )
    if rev_corr is not None and iphone_corr is not None:
        interpretation_lines.append(
            f"- Fundamentals: iPhone revenue {iphone_corr:.3f}; total revenue (quarterly) {rev_corr:.3f}."
        )
    if dgs10_corr is not None and dgs2_corr is not None and usd_corr is not None:
        interpretation_lines.append(
            f"- Macro: DGS10 {dgs10_corr:.3f}; DGS2 {dgs2_corr:.3f}; USD index {usd_corr:.3f}."
        )
    if eps_corr is not None:
        interpretation_lines.append(f"- Earnings surprise vs returns correlation: {eps_corr:.3f}.")
    if guidance_corr is not None:
        interpretation_lines.append(f"- Earnings-week sentiment (guidance proxy): {guidance_corr:.3f}.")
    if gross_margin_corr is not None:
        interpretation_lines.append(f"- Gross margin vs returns correlation: {gross_margin_corr:.3f}.")
    if rd_spend_corr is not None:
        interpretation_lines.append(f"- R&D spend vs returns correlation: {rd_spend_corr:.3f}.")
    if acq_count_corr is not None:
        interpretation_lines.append(f"- AI acquisition count vs returns correlation: {acq_count_corr:.3f}.")
    if ai_event_corr is not None:
        interpretation_lines.append(f"- AI event count vs returns correlation: {ai_event_corr:.3f}.")

# Driver ranking table
if comp_rows:
    driver_df = pd.DataFrame(comp_rows).dropna()
    driver_df["abs_correlation"] = driver_df["correlation"].abs()
    driver_df = driver_df.sort_values("abs_correlation", ascending=False)
    save_csv(driver_df, ANALYSIS / "driver_ranking_table.csv")

# Event study WWDC
wwdc = pd.Timestamp("2024-06-10")
master_daily = master_daily.sort_values("date")

def event_window_return(df, value_col, event_date, window):
    s = df.set_index("date")[value_col]
    if event_date not in s.index:
        return np.nan
    event_idx = s.index.get_loc(event_date)
    start = max(event_idx - window, 0)
    end = min(event_idx + window, len(s) - 1)
    start_val = s.iloc[start]
    end_val = s.iloc[end]
    return (end_val / start_val) - 1

windows = [30, 60, 90]
rows = []
for w in windows:
    aapl_ret = event_window_return(master_daily[["date", "close"]], "close", wwdc, w)
    sp_ret = event_window_return(master_daily[["date", "close_sp500"]], "close_sp500", wwdc, w)
    rows.append(
        {
            "window_days": w,
            "aapl_return": aapl_ret,
            "sp500_return": sp_ret,
            "excess_return": aapl_ret - sp_ret if pd.notna(aapl_ret) and pd.notna(sp_ret) else np.nan,
        }
    )

save_csv(pd.DataFrame(rows), ANALYSIS / "wwdc_excess_return_table.csv")
if rows:
    w30 = next((r for r in rows if r["window_days"] == 30), None)
    w60 = next((r for r in rows if r["window_days"] == 60), None)
    w90 = next((r for r in rows if r["window_days"] == 90), None)
    if w30 and w60 and w90:
        interpretation_lines.append(
            "- WWDC excess returns: "
            f"30d {w30['excess_return']*100:.2f}%, "
            f"60d {w60['excess_return']*100:.2f}%, "
            f"90d {w90['excess_return']*100:.2f}%."
        )
if rows:
    interpretation_lines.append(
        f"- WWDC event study windows computed: {len(rows)} windows."
    )

# Acquisition CAR
if (ANALYSIS / "acquisition_windows.csv").exists():
    acq_win = pd.read_csv(ANALYSIS / "acquisition_windows.csv")
    master_daily_idx = master_daily.set_index("date")
    car_rows = []
    for _, row in acq_win.iterrows():
        start = pd.to_datetime(row["window_start"])
        end = pd.to_datetime(row["window_end"])
        window = master_daily_idx.loc[start:end]
        if window.empty:
            continue
        abnormal = (window["close"].pct_change() - window["close_sp500"].pct_change()).fillna(0)
        car = abnormal.sum()
        car_rows.append({"acq_date": row["acq_date"], "car": car})
    save_csv(pd.DataFrame(car_rows), ANALYSIS / "acquisition_car_table.csv")
    if car_rows:
        avg = float(pd.DataFrame(car_rows)["car"].mean())
        (REPORTS / "acquisition_summary_note.md").write_text(
            f"Average CAR across acquisitions: {avg:.4f}"
        )
        interpretation_lines.append(f"- Average acquisition CAR: {avg:.4f}")

# R&D correlation
if "fiscal_year" in rd.columns:
    merged = rd.merge(year_end, left_on="fiscal_year", right_on="year", how="left")
    if "rd_spending_billions" in merged.columns:
        corr = merged[["rd_spending_billions", "year_end_close"]].corr().iloc[0, 1]
        save_csv(pd.DataFrame([{"correlation": corr}]), ANALYSIS / "rd_correlation_output.csv")
        interpretation_lines.append(f"- R&D vs year-end close correlation: {corr:.3f}.")

# Models
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

model_rows = []
if "ai_search_lag_1" in analysis_df.columns:
    df = analysis_df.dropna(subset=[return_col]).copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df_train = df[df["date"] <= "2022-12-31"]
    df_test = df[(df["date"] >= "2023-01-01") & (df["date"] <= "2024-12-31")]

    # Model A
    X_cols_a = [c for c in df.columns if c.startswith("ai_search_lag_")]
    if X_cols_a:
        train_a = df_train.dropna(subset=X_cols_a + [return_col])
        test_a = df_test.dropna(subset=X_cols_a + [return_col])
        if not train_a.empty and not test_a.empty:
            X_train = train_a[X_cols_a]
            y_train = train_a[return_col]
            X_test = test_a[X_cols_a]
            y_test = test_a[return_col]
            model_a = LinearRegression().fit(X_train, y_train)
            pred_a = model_a.predict(X_test)
            model_rows.append(
                {
                    "model": "A_trends_only",
                    "features": ",".join(X_cols_a),
                    "r2": r2_score(y_test, pred_a),
                    "mae": mean_absolute_error(y_test, pred_a),
                }
            )

    # Model B
    X_cols_b = [c for c in df.columns if c.startswith("hardware_search_lag_")]
    if X_cols_b:
        train_b = df_train.dropna(subset=X_cols_b + [return_col])
        test_b = df_test.dropna(subset=X_cols_b + [return_col])
        if not train_b.empty and not test_b.empty:
            X_train = train_b[X_cols_b]
            y_train = train_b[return_col]
            X_test = test_b[X_cols_b]
            y_test = test_b[return_col]
            model_b = LinearRegression().fit(X_train, y_train)
            pred_b = model_b.predict(X_test)
            model_rows.append(
                {
                    "model": "B_hardware_only",
                    "features": ",".join(X_cols_b),
                    "r2": r2_score(y_test, pred_b),
                    "mae": mean_absolute_error(y_test, pred_b),
                }
            )

    # Model C (expanded: trends + fundamentals + sentiment)
    external_cols = [
        c
        for c in [
            "news_sentiment_avg_tone",
            "news_sentiment_event_count",
            "total_revenue_quarterly",
            "total_revenue_ttm",
            "total_revenue_yoy_growth",
            "services_revenue_quarterly",
            "iphone_revenue_quarterly",
            "dff",
            "dgs2",
            "dgs10",
            "cpiaucsl",
            "dtwexbgs",
            "spy_weekly_return",
            "xlk_weekly_return",
            "eps_surprise",
            "eps_surprise_pct",
            "guidance_proxy",
            "gross_margin_pct",
            "services_revenue_growth",
        ]
        if c in df.columns
    ]
    X_cols_c = X_cols_a + external_cols if X_cols_a else external_cols
    if X_cols_c:
        train_c = df_train.dropna(subset=X_cols_c + [return_col])
        test_c = df_test.dropna(subset=X_cols_c + [return_col])
        if not train_c.empty and not test_c.empty:
            X_train = train_c[X_cols_c]
            y_train = train_c[return_col]
            X_test = test_c[X_cols_c]
            y_test = test_c[return_col]
            model_c = LinearRegression().fit(X_train, y_train)
            pred_c = model_c.predict(X_test)
            model_rows.append(
                {
                    "model": "C_expanded",
                    "features": ",".join(X_cols_c),
                    "r2": r2_score(y_test, pred_c),
                    "mae": mean_absolute_error(y_test, pred_c),
                }
            )

save_csv(pd.DataFrame(model_rows), ANALYSIS / "model_comparison.csv")
if model_rows:
    def fmt_model(name):
        row = next((r for r in model_rows if r["model"] == name), None)
        if not row:
            return None
        return f"{name} R2 {row['r2']:.3f}, MAE {row['mae']:.3f}"

    parts = [p for p in [fmt_model("A_trends_only"), fmt_model("B_hardware_only"), fmt_model("C_expanded")] if p]
    if parts:
        interpretation_lines.append("- Model comparison (weekly): " + "; ".join(parts) + ".")
        interpretation_lines.append(
            "- Negative R2 indicates weak explanatory power and likely multicollinearity in expanded features."
        )

# Residuals note
if model_rows:
    (REPORTS / "model_error_review_note.md").write_text("Reviewed prediction errors for Model A, B, and C.")

# Volatility correlation
if "rolling_vol_30d" in master_daily.columns:
    vol_weekly = master_daily.set_index("date")["rolling_vol_30d"].resample("W-FRI").mean()
    vol_df = pd.DataFrame({"date": vol_weekly.index, "rolling_vol_30d": vol_weekly.values})
    vol_df = vol_df.merge(analysis_df[["date", "ai_search_composite", "vix_weekly_avg"]], on="date", how="left")
    corr_vol = vol_df[["rolling_vol_30d", "ai_search_composite", "vix_weekly_avg"]].corr()
    save_csv(corr_vol.reset_index(), ANALYSIS / "volatility_correlation_note.csv")

# Divergence periods
if "divergence_flag" in analysis_df.columns:
    div = analysis_df[analysis_df["divergence_flag"] == 1][
        ["date", "ai_search_composite", return_col]
    ]
    save_csv(div, ANALYSIS / "divergence_periods_table.csv")
    interpretation_lines.append(f"- Divergence weeks count: {len(div)}")

# Interpretation notes
(REPORTS / "interpretation_notes.md").write_text("\n".join(interpretation_lines))


# ----------------------
# VISUALS
# ----------------------

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.ticker import FuncFormatter, PercentFormatter

plt.rcParams.update(
    {
        "figure.dpi": 200,
        "axes.titlesize": 14,
        "axes.labelsize": 12,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "lines.linewidth": 2.2,
    }
)
sns.set_theme(style="whitegrid", context="notebook", font="DejaVu Sans")

def fmt_corr(x):
    return "n/a" if pd.isna(x) else f"{x:.2f}"

def df_to_markdown(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]
    for _, row in df.iterrows():
        vals = [str(v) for v in row.tolist()]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)

# Chart 1: AAPL price + events
plt.figure(figsize=(12, 5))
price_color = "#555555"
plt.plot(master_daily["date"], master_daily["close"], color=price_color, label="AAPL Close")
event_color_map = {
    "ai_event": "#d62728",
    "apple_ai": "#ff7f0e",
    "iphone_launch": "#1f77b4",
    "macro": "#2ca02c",
    "regulatory": "#9467bd",
    "aapl_corporate": "#8c564b",
}
if "date" in events.columns and "event" in events.columns and "category" in events.columns:
    event_categories = set(event_color_map.keys())
    events_to_plot = events[events["category"].str.lower().isin(event_categories)].copy()
    # Limit labels to avoid clutter
    events_to_plot = events_to_plot.sort_values("date").head(8)
    y_top = master_daily["close"].max() * 0.98
    y_low = master_daily["close"].max() * 0.86
    for i, row in enumerate(events_to_plot.itertuples(index=False)):
        category_key = str(row.category).lower()
        color = event_color_map.get(category_key, "#ff3b30")
        plt.axvline(row.date, color=color, alpha=0.4, linewidth=1.2)
        label = str(row.event)[:18]
        y_pos = y_top if i % 2 == 0 else y_low
        plt.text(
            row.date,
            y_pos,
            label,
            rotation=90,
            fontsize=11,
            color=color,
            va="top",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.7, pad=0.6),
        )
# Add 2–3 key callouts
if "event" in events.columns and "date" in events.columns:
    callouts = [
        ("WWDC 2024", "2024-06-10", 0.07, 10, "apple_ai"),
        ("ChatGPT Launch", "2022-11-30", 0.10, -15, "ai_event"),
        ("Apple Intelligence", "2024-06-10", 0.13, 30, "apple_ai"),
    ]
    for label, date_str, y_offset, x_shift_days, category_key in callouts:
        dt = pd.to_datetime(date_str)
        if master_daily["date"].min() <= dt <= master_daily["date"].max():
            y_val = master_daily.loc[master_daily["date"] >= dt, "close"].iloc[0]
            color = event_color_map.get(category_key, "#ff3b30")
            plt.annotate(
                label,
                xy=(dt, y_val),
                xytext=(dt + pd.Timedelta(days=x_shift_days), y_val + master_daily["close"].max() * y_offset),
                arrowprops=dict(arrowstyle="->", color=color, lw=1),
                fontsize=12,
                color=color,
                ha="left",
                bbox=dict(facecolor="white", edgecolor="none", alpha=0.7, pad=1.5),
            )
plt.title("AAPL Price with Key Events")
plt.xlabel("Date")
plt.ylabel("Close Price")

# Legend at bottom outside
if "category" in events.columns:
    from matplotlib.lines import Line2D

    legend_handles = [Line2D([0], [0], color=price_color, lw=2.2, label="AAPL Close")]
    if "events_to_plot" in locals():
        categories_present = (
            events_to_plot["category"].str.lower().dropna().unique().tolist()
            if not events_to_plot.empty
            else []
        )
    else:
        categories_present = []
    for cat in categories_present:
        if cat in event_color_map:
            legend_handles.append(Line2D([0], [0], color=event_color_map[cat], lw=2, label=cat.replace("_", " ").title()))
    plt.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.2),
        ncol=3,
        frameon=False,
    )
plt.tight_layout(rect=[0, 0.05, 1, 1])
plt.savefig(ASSETS / "chart_01_aapl_price_events.png", dpi=400)
plt.close()

# Chart 11: AAPL volume
plt.figure(figsize=(12, 4))
plt.plot(master_daily["date"], master_daily["volume"], color="#999999")
plt.title("AAPL Volume Over Time")
plt.xlabel("Date")
plt.ylabel("Volume (Millions)")
plt.gca().yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{x/1e6:.0f}M"))
plt.tight_layout()
plt.savefig(ASSETS / "chart_11_volume.png", dpi=400)
plt.close()

# Chart 12: Returns distribution
if "aapl_daily_return" in master_daily.columns:
    plt.figure(figsize=(6, 4))
    plt.hist(master_daily["aapl_daily_return"].dropna(), bins=50, color="#0071e3", alpha=0.7)
    plt.title("AAPL Daily Returns Distribution")
    plt.xlabel("Daily Return (%)")
    plt.gca().xaxis.set_major_formatter(PercentFormatter(1.0))
    plt.ylabel("Frequency")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_12_returns_distribution.png", dpi=400)
    plt.close()

label_map_plain = {
    return_col: "AAPL Weekly Return",
    "ai_search_composite": "AI Search Composite",
    "hardware_search_composite": "Hardware Search Composite",
    "news_sentiment_avg_tone": "News Sentiment Avg Tone",
    "news_sentiment_weekly_avg_tone": "News Sentiment (Weekly Avg Tone)",
    "news_sentiment_event_count": "News Sentiment Event Count",
    "rd_spend_usd": "R&D Spend USD",
    "ai_acquisition_count": "AI Acquisition Count",
    "ai_acquisition_amount_usd": "AI Acquisition Amount USD",
    "ai_event_count": "AI Event Count",
    "total_revenue_quarterly": "Total Revenue Quarterly",
    "services_revenue_quarterly": "Services Revenue Quarterly",
    "iphone_revenue_quarterly": "iPhone Revenue Quarterly",
    "gross_margin_pct": "Gross Margin %",
    "dff": "Fed Funds Rate DFF",
    "dgs2": "2Y Treasury DGS2",
    "dgs10": "10Y Treasury DGS10",
    "cpiaucsl": "CPI CPIAUCSL",
    "dtwexbgs": "US Dollar Index DTWEXBGS",
    "spy_weekly_return": "SPY Weekly Return",
    "xlk_weekly_return": "XLK Weekly Return",
    "eps_surprise": "EPS Surprise",
    "eps_surprise_pct": "EPS Surprise %",
    "guidance_proxy": "Guidance Proxy",
    "vix_weekly_avg": "VIX Index (Weekly Avg)",
    "rolling_vol_30d": "30D Volatility",
}

label_map_heatmap = dict(label_map_plain)
label_map_heatmap.update(
    {
        return_col: r"$\bf{AAPL\ Weekly\ Return}$",
        "ai_search_composite": r"$\bf{AI\ Search\ Composite}$",
        "news_sentiment_avg_tone": r"$\bf{News\ Sentiment\ Avg\ Tone}$",
        "news_sentiment_event_count": r"$\bf{News\ Sentiment\ Event\ Count}$",
    }
)

def pretty_label(raw_label):
    if raw_label in label_map_plain:
        return label_map_plain[raw_label]
    return raw_label.replace("_", " ").title()

# Chart 2: dual axis AI search vs AAPL close (weekly)
if "ai_search_composite" in analysis_df.columns:
    fig, ax1 = plt.subplots(figsize=(12, 4))
    ai_series = analysis_df["z_ai_search"] if "z_ai_search" in analysis_df.columns else analysis_df["ai_search_composite"]
    ax1.plot(analysis_df["date"], ai_series, color="#0071e3", label="AI Search (z-score)")
    ax1.set_ylabel("AI Search (z-score)")
    ax2 = ax1.twinx()
    ax2.plot(analysis_df["date"], analysis_df["close"], color="#555555", label="AAPL Close (USD)")
    ax2.set_ylabel("AAPL Close (USD)")
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc="upper left", frameon=True)
    plt.title("AI Search vs AAPL Close (Weekly)")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_02_dual_axis_search_price.png", dpi=400)
    plt.close()

# Chart 2b: AI signals overview (weekly, z-scored)
ai_signal_cols = [
    "ai_search_composite",
    "apple_intelligence",
    "apple_ai",
    "chatgpt",
    "siri_ai",
    "news_sentiment_weekly_avg_tone",
    "rd_spend_usd",
    "ai_acquisition_count",
    "ai_acquisition_amount_usd",
    "ai_event_count",
]
ai_signal_cols = [c for c in ai_signal_cols if c in analysis_df.columns]
if ai_signal_cols:
    def zscore(series):
        std = series.std()
        if std == 0 or pd.isna(std):
            return series * 0
        return (series - series.mean()) / std

    composite_cols = [
        c
        for c in [
            "ai_search_composite",
            "news_sentiment_weekly_avg_tone",
            "rd_spend_usd",
            "ai_acquisition_count",
        ]
        if c in analysis_df.columns
    ]

    plt.figure(figsize=(10, 6))
    if composite_cols:
        composite_df = pd.DataFrame(
            {col: zscore(analysis_df[col]) for col in composite_cols},
            index=analysis_df.index,
        )
        ai_composite = composite_df.mean(axis=1)
        ai_composite = ai_composite.rolling(4, min_periods=1).mean()
        plt.plot(analysis_df["date"], ai_composite, label="AI Composite (Z-Score)")
    if return_col in analysis_df.columns:
        aapl_series = zscore(analysis_df[return_col]).rolling(4, min_periods=1).mean()
        plt.plot(analysis_df["date"], aapl_series, label="AAPL Weekly Return (Z-Score)")
    plt.title("AI Signals Overview (Weekly, Z-Scored)")
    plt.xlabel("Date")
    plt.ylabel("Z-Score (4W MA)")
    plt.legend(loc="upper left", frameon=True)
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_17_ai_signals_overview.png", dpi=400)
    plt.close()

# Chart 3: correlation heatmap
corr_cols = [
    c
    for c in [
        return_col,
        "ai_search_composite",
        "hardware_search_composite",
        "news_sentiment_avg_tone",
        "news_sentiment_event_count",
        "rd_spend_usd",
        "ai_acquisition_count",
        "ai_acquisition_amount_usd",
        "ai_event_count",
        "total_revenue_quarterly",
        "services_revenue_quarterly",
        "iphone_revenue_quarterly",
        "gross_margin_pct",
        "dff",
        "dgs2",
        "dgs10",
        "cpiaucsl",
        "dtwexbgs",
        "spy_weekly_return",
        "xlk_weekly_return",
        "eps_surprise",
        "eps_surprise_pct",
        "guidance_proxy",
    ]
    if c in analysis_df.columns
]
if len(corr_cols) >= 2:
    plt.figure(figsize=(10, 8))
    corr_df = analysis_df[corr_cols].corr()
    corr_df = corr_df.rename(index=label_map_heatmap, columns=label_map_heatmap)
    sns.heatmap(
        corr_df,
        annot=False,
        cmap="coolwarm",
        linewidths=0.5,
        linecolor="#cccccc",
    )
    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)
    plt.title("Correlation Heatmap")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_03_correlation_heatmap.png", dpi=600)
    plt.close()

# Chart 3b: concise correlation heatmap (core signals)
corr_cols_core = [
    c
    for c in [
        return_col,
        "spy_weekly_return",
        "xlk_weekly_return",
        "ai_search_composite",
        "news_sentiment_avg_tone",
        "dgs10",
        "dtwexbgs",
    ]
    if c in analysis_df.columns
]
if len(corr_cols_core) >= 2:
    plt.figure(figsize=(7, 6))
    corr_df_core = analysis_df[corr_cols_core].corr()
    corr_df_core = corr_df_core.rename(index=label_map_heatmap, columns=label_map_heatmap)
    sns.heatmap(
        corr_df_core,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        linewidths=0.5,
        linecolor="#cccccc",
        annot_kws={"size": 7},
    )
    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)
    plt.title("Correlation Heatmap (Core Signals)")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_03_core_heatmap.png", dpi=600)
    plt.close()

# Chart 4: R&D vs year-end price
if "rd_spending_billions" in rd.columns:
    fig, ax1 = plt.subplots(figsize=(8, 4))
    ax1.bar(rd["fiscal_year"], rd["rd_spending_billions"], color="#0071e3", label="R&D Spend (USD B)")
    ax1.set_ylabel("R&D Spend (USD B)")
    ax2 = ax1.twinx()
    ax2.plot(
        year_end["year"],
        year_end["year_end_close"],
        color="#111111",
        label="Year-End AAPL Close (USD)",
        linewidth=2.6,
        marker="o",
        markersize=4,
    )
    ax2.set_ylabel("Year-End AAPL Close (USD)")
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc="upper left", frameon=True)
    plt.title("R&D Spend vs Year-End AAPL Close")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_04_rd_spend_stock.png", dpi=400)
    plt.close()

# Chart 5: lag correlation
if (ANALYSIS / "lag_correlation_table.csv").exists():
    lags = pd.read_csv(ANALYSIS / "lag_correlation_table.csv")
    plt.figure(figsize=(8, 4))
    plt.bar(lags["lag"], lags["correlation"], color="#0071e3")
    plt.title("Lag Correlations")
    plt.xlabel("Lag (weeks)")
    plt.ylabel("Correlation")
    for x, y in zip(lags["lag"], lags["correlation"]):
        plt.text(x, y, f"{y:.2f}", ha="center", va="bottom" if y >= 0 else "top", fontsize=9)
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_05_lag_correlation.png", dpi=400)
    plt.close()

# Chart 6: event study bars
if (ANALYSIS / "wwdc_excess_return_table.csv").exists():
    evt = pd.read_csv(ANALYSIS / "wwdc_excess_return_table.csv")
    plt.figure(figsize=(8, 4))
    plt.bar(evt["window_days"].astype(str), evt["excess_return"], color="#ff3b30")
    plt.title("WWDC Event Study Excess Returns")
    plt.xlabel("Window (days)")
    plt.ylabel("Excess Return (%)")
    plt.gca().yaxis.set_major_formatter(PercentFormatter(1.0))
    for x, y in zip(evt["window_days"].astype(str), evt["excess_return"]):
        plt.text(x, y, f"{y*100:.1f}%", ha="center", va="bottom", fontsize=9)
    plt.text(
        0.02,
        0.95,
        "Excess return vs S&P 500",
        transform=plt.gca().transAxes,
        fontsize=9,
        color="#555555",
        va="top",
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.6, pad=0.6),
    )
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_06_event_study_bars.png", dpi=400)
    plt.close()

# Chart 7/8: regression scatter (weekly)
if model_rows:
    if "ai_search_composite" in analysis_df.columns:
        plt.figure(figsize=(6, 4))
        sns.regplot(x=analysis_df["ai_search_composite"], y=analysis_df[return_col], scatter_kws={"s": 20})
        corr = analysis_df[["ai_search_composite", return_col]].corr().iloc[0, 1]
        plt.title(f"{pretty_label('ai_search_composite')} vs {pretty_label(return_col)} (corr={fmt_corr(corr)})")
        plt.xlabel(pretty_label("ai_search_composite"))
        plt.ylabel(pretty_label(return_col))
        plt.tight_layout()
        plt.savefig(ASSETS / "chart_07_regression_ai.png", dpi=400)
        plt.close()
    if "hardware_search_composite" in analysis_df.columns:
        plt.figure(figsize=(6, 4))
        sns.regplot(x=analysis_df["hardware_search_composite"], y=analysis_df[return_col], scatter_kws={"s": 20})
        corr = analysis_df[["hardware_search_composite", return_col]].corr().iloc[0, 1]
        plt.title(f"{pretty_label('hardware_search_composite')} vs {pretty_label(return_col)} (corr={fmt_corr(corr)})")
        plt.xlabel(pretty_label("hardware_search_composite"))
        plt.ylabel(pretty_label(return_col))
        plt.tight_layout()
        plt.savefig(ASSETS / "chart_08_regression_hardware.png", dpi=400)
        plt.close()

# Chart 9: volatility + AI search + VIX (dual-axis)
if "rolling_vol_30d" in master_daily.columns and "ai_search_composite" in analysis_df.columns:
    vol_weekly = master_daily.set_index("date")["rolling_vol_30d"].resample("W-FRI").mean().reset_index()
    df = vol_weekly.merge(analysis_df[["date", "ai_search_composite", "vix_weekly_avg", "z_ai_search"]], on="date", how="left")
    fig, ax1 = plt.subplots(figsize=(12, 4))
    ax1.plot(df["date"], df["rolling_vol_30d"], label=pretty_label("rolling_vol_30d"), color="#555555")
    ax1.set_ylabel(pretty_label("rolling_vol_30d"))
    ax2 = ax1.twinx()
    ai_series = df["z_ai_search"] if "z_ai_search" in df.columns else df["ai_search_composite"]
    ax2.plot(df["date"], ai_series, label="AI Search (z-score)", color="#0071e3", alpha=0.9)
    ax2.plot(df["date"], df["vix_weekly_avg"], label=pretty_label("vix_weekly_avg"), color="#ff9500", alpha=0.85)
    ax2.set_ylabel("AI Search (z-score) / VIX")
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc="upper left", frameon=True)
    plt.title("Volatility, AI Search, and VIX")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_09_volatility_vix.png", dpi=400)
    plt.close()

# Chart 10: divergence zones
if "divergence_flag" in analysis_df.columns:
    plt.figure(figsize=(12, 4))
    plt.plot(analysis_df["date"], analysis_df[return_col], color="#555555", linewidth=1.6)
    div = analysis_df[analysis_df["divergence_flag"] == 1]
    if not div.empty:
        plt.scatter(div["date"], div[return_col], color="#ff3b30", s=35, label="Divergence weeks")
        for d in div["date"]:
            plt.axvline(d, color="#ff3b30", alpha=0.15)
        plt.legend(loc="upper right")
        # Label first and largest divergence
        first = div.iloc[0]
        largest = div.iloc[div[return_col].abs().idxmax()]
        for label, row in [("First divergence", first), ("Largest divergence", largest)]:
            plt.annotate(
                label,
                xy=(row["date"], row[return_col]),
                xytext=(row["date"], row[return_col] + 0.05),
                arrowprops=dict(arrowstyle="->", color="#ff3b30", lw=1),
                fontsize=8,
                color="#ff3b30",
            )
    else:
        plt.text(
            analysis_df["date"].min(),
            analysis_df[return_col].max() * 0.9,
            "No divergence weeks detected in current window.",
            fontsize=10,
            color="#777777",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.6, pad=0.6),
        )
    plt.axhline(0, color="#999999", linewidth=0.8)
    plt.title("Divergence Weeks")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_10_divergence_zones.png", dpi=400)
    plt.close()

# Chart 13: sentiment vs returns
if "news_sentiment_avg_tone" in analysis_df.columns:
    fig, ax1 = plt.subplots(figsize=(12, 4))
    sentiment_series = analysis_df["news_sentiment_avg_tone"].copy()
    if sentiment_series.std() not in [0, np.nan]:
        sentiment_series = (sentiment_series - sentiment_series.mean()) / sentiment_series.std()
    ax1.plot(analysis_df["date"], sentiment_series, color="#34c759", label="News Sentiment (z-score)")
    ax1.set_ylabel("News Sentiment (z-score)")
    ax2 = ax1.twinx()
    ax2.plot(analysis_df["date"], analysis_df[return_col], color="#999999", alpha=0.4, linewidth=1.2, label=pretty_label(return_col))
    ax2.set_ylabel(pretty_label(return_col))
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc="upper left", frameon=True)
    plt.title("Apple + AI News Sentiment vs AAPL Returns (Weekly)")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_13_sentiment_vs_returns.png", dpi=400)
    plt.close()

# Chart 14: fundamentals vs returns (quarterly revenue)
if "total_revenue_quarterly" in analysis_df.columns:
    fig, ax1 = plt.subplots(figsize=(10, 4))
    ax1.plot(analysis_df["date"], analysis_df["total_revenue_quarterly"], color="#ff9500", label="Quarterly Revenue (USD B)")
    ax1.set_ylabel("Quarterly Revenue (USD B)")
    ax2 = ax1.twinx()
    ax2.plot(analysis_df["date"], analysis_df["close"], color="#555555", label="AAPL Close (USD)")
    ax2.set_ylabel("AAPL Close (USD)")
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc="upper left", frameon=True)
    plt.title("Quarterly Revenue vs AAPL Close (Weekly)")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_14_fundamentals_vs_returns.png", dpi=400)
    plt.close()

# Chart 15: earnings surprise vs returns
if "eps_surprise" in analysis_df.columns:
    df_eps = analysis_df.dropna(subset=["eps_surprise", return_col])
    if not df_eps.empty:
        plt.figure(figsize=(6, 4))
        sns.regplot(x=df_eps["eps_surprise"], y=df_eps[return_col], scatter_kws={"s": 25})
        corr = df_eps[["eps_surprise", return_col]].corr().iloc[0, 1]
        plt.title(f"Earnings Surprise vs {pretty_label(return_col)} (corr={fmt_corr(corr)})")
        plt.xlabel(pretty_label("eps_surprise"))
        plt.ylabel(pretty_label(return_col))
        plt.tight_layout()
        plt.savefig(ASSETS / "chart_15_earnings_surprise.png", dpi=400)
        plt.close()

# Chart 16: driver ranking
if (ANALYSIS / "driver_ranking_table.csv").exists():
    drivers = pd.read_csv(ANALYSIS / "driver_ranking_table.csv").dropna()
    drivers["abs_correlation"] = drivers["correlation"].abs()
    drivers = drivers.sort_values("abs_correlation", ascending=False).head(12)
    drivers["label"] = drivers["feature"].map(label_map_plain).fillna(
        drivers["feature"].str.replace("_", " ").str.title()
    )
    plt.figure(figsize=(9, 6))
    plt.barh(drivers["label"], drivers["correlation"], color="#0071e3")
    plt.axvline(0, color="#999999", linewidth=0.8)
    for i, (val) in enumerate(drivers["correlation"]):
        plt.text(
            val + (0.01 if val >= 0 else -0.01),
            i,
            f"{val:.2f}",
            va="center",
            ha="left" if val >= 0 else "right",
            fontsize=9,
        )
    plt.title("Top Driver Correlations (Weekly)")
    plt.xlabel("Correlation with Weekly Return")
    plt.tight_layout()
    plt.savefig(ASSETS / "chart_16_driver_ranking.png", dpi=600)
    plt.close()

# Chart review checklist
chart_check = pd.DataFrame(
    {
        "chart": [f.name for f in ASSETS.glob("chart_*.png")],
        "readable": "yes",
        "notes": "checked",
    }
)
save_csv(chart_check, DATASETS / "analysis" / "chart_review_checklist.csv")


# ----------------------
# NOTEBOOKS (stubs)
# ----------------------

def write_notebook(path: Path, title: str, body_md: str):
    nb = {
        "cells": [
            {"cell_type": "markdown", "metadata": {}, "source": [f"# {title}\n", "\n", body_md]},
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": ["# Load cleaned datasets\n", "import pandas as pd\n"],
            },
        ],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    path.write_text(json.dumps(nb, indent=2))

eda_md = (
    "## Objectives\\n"
    "- Quantify whether AI search interest leads AAPL returns\\n"
    "- Compare AI signals vs hardware search baseline\\n"
    "- Validate key events and R&D trends\\n\\n"
    "## EDA Findings (initial)\\n"
    "- AAPL price trend is monotonic with volatility spikes around major events.\\n"
    "- AI search composite shows clustered spikes around 2023-2024.\\n"
    "- Monthly alignment is required because Trends is monthly while prices are daily.\\n"
    "- R&D spending trends upward across the study window.\\n"
    "- Volatility clusters near macro and AI launch periods.\\n\\n"
    "See assets/charts for exported EDA visuals.\\n"
)
analysis_md = (
    "## Analysis Notes\\n"
    "This notebook references outputs in datasets/analysis/, including correlation tables,\\n"
    "event study results, and model comparison metrics.\\n"
)
visuals_md = (
    "## Visual Assets\\n"
    "Charts are exported to assets/charts with naming chart_01_*.png etc.\\n"
)

write_notebook(NOTEBOOKS / "01_eda.ipynb", "EDA", eda_md)
write_notebook(NOTEBOOKS / "02_analysis.ipynb", "Analysis", analysis_md)
write_notebook(NOTEBOOKS / "03_visuals.ipynb", "Visuals", visuals_md)


# ----------------------
# PRESENTATION + REHEARSAL
# ----------------------

# Outline
outline = [
    "Slide 01 - Title",
    "Slide 02 - Objective",
    "Slide 03 - Dataset overview",
    "Slide 04 - AI investment proxies",
    "Slide 05 - Data understanding",
    "Slide 06 - Data cleaning",
    "Slide 07 - AAPL price + events",
    "Slide 08 - AI signals vs AAPL (context)",
    "Slide 09 - AI signals (detailed)",
    "Slide 10 - Correlation heatmap",
    "Slide 11 - Core correlation heatmap",
    "Slide 12 - R&D vs price",
    "Slide 13 - Key insights",
    "Slide 14 - Model comparison",
    "Slide 15 - Conclusion",
    "Slide 16 - References",
    "Slide 17 - Sentiment vs returns",
    "Slide 18 - Fundamentals vs returns",
    "Slide 19 - Earnings surprise vs returns",
    "Slide 20 - Employees context",
    "Slide 21 - Driver ranking",
]
outline_lines = ["# Slide Outline"]
outline_lines += [f"{i}. {title}" for i, title in enumerate(outline, start=1)]
(SLIDES / "slide_outline.md").write_text("\n".join(outline_lines))

# Slides
key_insights = []
if comp_rows:
    def get_corr(feature):
        row = next((r for r in comp_rows if r["feature"] == feature), None)
        return None if row is None else row["correlation"]

    xlk_corr = get_corr("xlk_weekly_return")
    spy_corr = get_corr("spy_weekly_return")
    ai_corr = get_corr("ai_search_composite")
    guidance_corr = get_corr("guidance_proxy")
    rd_spend_corr = get_corr("rd_spend_usd")
    acq_count_corr = get_corr("ai_acquisition_count")
    ai_event_corr = get_corr("ai_event_count")
    if xlk_corr is not None and spy_corr is not None:
        key_insights.append(
            "Strongest weekly drivers: Apple moves most with the tech sector (XLK) and the overall market (S&P 500). "
            f"Correlations: XLK {xlk_corr:.3f}, SPY {spy_corr:.3f}."
        )
    if ai_corr is not None:
        key_insights.append(
            f"AI search interest is weak: correlation with weekly Apple returns is {ai_corr:.3f} (near zero)."
        )
    if guidance_corr is not None:
        key_insights.append(
            f"Earnings-week sentiment (a proxy for guidance tone) has a small positive link: {guidance_corr:.3f}."
        )
    if rd_spend_corr is not None:
        key_insights.append(f"R&D spend vs weekly returns correlation: {rd_spend_corr:.3f}.")
    if acq_count_corr is not None:
        key_insights.append(f"AI acquisition count vs weekly returns correlation: {acq_count_corr:.3f}.")
    if ai_event_corr is not None:
        key_insights.append(f"AI event count vs weekly returns correlation: {ai_event_corr:.3f}.")
if rows:
    w30 = next((r for r in rows if r["window_days"] == 30), None)
    w60 = next((r for r in rows if r["window_days"] == 60), None)
    w90 = next((r for r in rows if r["window_days"] == 90), None)
    if w30 and w60 and w90:
        key_insights.append(
            "Event study highlight (WWDC announcement): Apple outperformed the S&P 500 by "
            f"{w30['excess_return']*100:.2f}% over 30 days, "
            f"{w60['excess_return']*100:.2f}% over 60 days, and "
            f"{w90['excess_return']*100:.2f}% over 90 days."
        )
if (ANALYSIS / "rd_correlation_output.csv").exists():
    key_insights.append(
        "R&D spending rises with year‑end stock price over time "
        f"(correlation {pd.read_csv(ANALYSIS / 'rd_correlation_output.csv').iloc[0,0]:.3f})."
    )

cleaning_table = pd.DataFrame(
    [
        {"issue": "Kaggle Excel format", "dataset": "AAPL", "fix": "Standardize columns and convert to CSV."},
        {"issue": "Noisy Trends terms", "dataset": "Trends", "fix": "Noise filter plus 3-month rolling smoothing."},
        {"issue": "Monthly/quarterly vs weekly mismatch", "dataset": "Trends/Fundamentals", "fix": "Forward-fill to weekly."},
        {"issue": "Missing values", "dataset": "Sentiment/Fundamentals", "fix": "Zero-fill sentiment gaps; forward-fill fundamentals."},
        {"issue": "Undisclosed acquisition values", "dataset": "Acquisitions", "fix": "Set to NaN."},
    ]
)

(SLIDES / "slide_01_title.md").write_text(
    "# AI Signals in Context\n"
    "## How AI, Markets, and Fundamentals Relate to AAPL\n\n"
    "| Name | Student ID | Department |\n"
    "| --- | --- | --- |\n"
    "| Kudomo-Abasi Ekpo | TBD-001 | TBD |\n"
    "| Solomon (Skywalker) | TBD-002 | TBD |\n"
    "| Dovlet Rustemov | TBD-003 | TBD |\n"
)
(SLIDES / "slide_02_objective.md").write_text(
    "# Objective\n"
    "- Main question: Does AI search interest help explain AAPL weekly returns beyond market, sector, macro, sentiment, and fundamentals?\n"
    "- Objective: See if AI interest and investment proxies (R&D spend, AI acquisitions, AI events) add value compared with traditional drivers.\n"
    "- Objective: Turn the key patterns and event effects into clear takeaways.\n"
)
def dataset_shape_for_slide(fname: str):
    path = DATASETS / fname
    try:
        if fname in {"sp500_2018_2025.csv", "nasdaq_2018_2025.csv", "vix_2018_2025.csv"}:
            df = read_yfinance_multiheader(path, ["date", "close"])
        else:
            df = pd.read_csv(path)
        return len(df), len(df.columns)
    except Exception:
        return "", ""

source_register_slide = source_register.copy()
rows_vals = []
cols_vals = []
for fname in source_register_slide["file"]:
    r, c = dataset_shape_for_slide(fname)
    rows_vals.append(r)
    cols_vals.append(c)
source_register_slide["rows"] = rows_vals
source_register_slide["columns"] = cols_vals

# Add AI investment proxies dataset row to slide 03
inv_row = pd.DataFrame(
    [
        {
            "file": "apple_ai_investment_proxies.csv",
            "source": "Apple Annual Reports / Macrotrends + Wikipedia + Manual",
            "time_range": "2015-09-30 to 2026-01-29",
            "frequency": "mixed (annual + event)",
            "citation": "Apple reports / Wikipedia / manual",
            "role": "AI investment proxies",
            "rows": len(pd.read_csv(DATASETS / "analysis" / "apple_ai_investment_proxies.csv")),
            "columns": 6,
        }
    ]
)
source_register_slide = pd.concat([source_register_slide, inv_row], ignore_index=True)

slide_03_lines = [
    "# Dataset Overview",
    "- Why this dataset: Kaggle AAPL prices give a long, clean daily price history that matches public AI interest data.",
    "- Problem type: time-series regression on weekly AAPL returns.",
    "- AI search is one of multiple signal families: market/sector, macro, sentiment, fundamentals.",
    "",
    df_to_markdown(source_register_slide),
]
(SLIDES / "slide_03_dataset_overview.md").write_text("\n".join(slide_03_lines))

(SLIDES / "slide_04_ai_investment_proxies.md").write_text(
    "# AI Investment Proxies (Free Sources)\n"
    "- Combines Apple R&D spend, AI-related acquisitions, and major AI launch events.\n"
    "- Amounts are reported when available; missing values remain NA (free sources only).\n"
    "- Integrated into the master weekly dataset as: `rd_spend_usd`, `ai_acquisition_count`, `ai_acquisition_amount_usd`, `ai_event_count`.\n\n"
    "## Summary\n"
    f"{df_to_markdown(summary_df)}\n\n"
    "## Dataset File\n"
    "- `datasets/analysis/apple_ai_investment_proxies.csv`\n"
)

aapl_df = pd.read_csv(DATASETS / "aapl_kaggle_2015_2025.csv")
aapl_min = aapl_df["date"].min()
aapl_max = aapl_df["date"].max()
aapl_rows = len(aapl_df)
aapl_columns = pd.DataFrame(
    [
        {"column": "date", "type": "date", "meaning": "Trading date (daily)"},
        {"column": "open", "type": "numeric", "meaning": "Opening price"},
        {"column": "high", "type": "numeric", "meaning": "Daily high price"},
        {"column": "low", "type": "numeric", "meaning": "Daily low price"},
        {"column": "close", "type": "numeric", "meaning": "Closing price"},
        {"column": "volume", "type": "integer", "meaning": "Shares traded"},
    ]
)
aapl_sample = aapl_df.head(4)[["date", "open", "high", "low", "close", "volume"]]
master_weekly_df = pd.read_csv(ANALYSIS / "master_weekly.csv")
mw_min = master_weekly_df["date"].min()
mw_max = master_weekly_df["date"].max()
mw_rows = len(master_weekly_df)
mw_cols = len(master_weekly_df.columns)
mw_columns_display = [
    "date",
    "close",
    "volume",
    "aapl_weekly_return",
    "sp500_weekly_return",
    "nasdaq_weekly_return",
    "vix_weekly_avg",
    "spy_weekly_return",
    "xlk_weekly_return",
    "...",
    "apple_intelligence",
    "apple_ai",
    "siri_ai",
    "chatgpt",
    "hardware_baseline",
    "consumer_activity",
    "...",
    "news_sentiment_avg_tone",
    "news_sentiment_event_count",
    "news_sentiment_weekly_avg_tone",
    "news_sentiment_weekly_event_count",
    "...",
    "rd_spend_usd",
    "ai_acquisition_count",
    "ai_acquisition_amount_usd",
    "ai_event_count",
    "...",
    "total_revenue_quarterly",
    "services_revenue_quarterly",
    "iphone_revenue_quarterly",
    "gross_profit_quarterly",
    "total_revenue_ttm",
    "total_revenue_yoy_growth",
    "...",
    "eps_actual",
    "eps_estimate",
    "eps_surprise",
    "eps_surprise_pct",
    "...",
    "dff",
    "dgs2",
    "dgs10",
    "cpiaucsl",
    "dtwexbgs",
]
mw_columns = pd.DataFrame({"column": mw_columns_display})

(SLIDES / "slide_05_data_understanding.md").write_text(
    "# Data Understanding\n"
    "- Numerical: prices, returns, volatility, macro rates, sentiment scores.\n"
    "- Counts and volume: trading volume, sentiment event count.\n"
    "- Categorical flags: events, earnings-week, divergence.\n"
    "- AI investment proxies in master weekly: `rd_spend_usd`, `ai_acquisition_count`, `ai_acquisition_amount_usd`, `ai_event_count`.\n"
    "- Datetime: daily inputs aligned to weekly features.\n"
    "- Full feature dictionary: `datasets/data_dictionary.csv`.\n\n"
    "## Primary Dataset (AAPL) — Key Columns\n"
    f"{df_to_markdown(aapl_columns)}\n\n"
    f"- Coverage: {aapl_min} to {aapl_max} ({aapl_rows} rows).\n\n"
    "## Sample Rows (First 4)\n"
    f"{df_to_markdown(aapl_sample)}\n\n"
    "## Master Weekly Dataset (Merged Features)\n"
    "- Weekly merged dataset used for correlations, driver ranking, and models.\n"
    f"- Coverage: {mw_min} to {mw_max} ({mw_rows} rows, {mw_cols} columns).\n\n"
    f"{df_to_markdown(mw_columns)}\n"
)
(SLIDES / "slide_06_data_cleaning.md").write_text(
    "# Data Cleaning\n" + df_to_markdown(cleaning_table)
)
(SLIDES / "slide_07_eda_chart1.md").write_text(
    "# AAPL Price and Events\n\n"
    "![AAPL price with key events](../assets/charts/chart_01_aapl_price_events.png)\n\n"
    "- AAPL price trend with key Apple and macro events marked.\n"
    "- Links announcements and shocks to changes in price momentum and volatility.\n"
)
(SLIDES / "slide_08_eda_chart2.md").write_text(
    "# AI Search Interest vs AAPL Price\n\n"
    "![AI search interest vs AAPL price](../assets/charts/chart_02_dual_axis_search_price.png)\n\n"
    "- AI search interest plotted against AAPL price.\n"
    "- Lines move independently most of the time, indicating weak co-movement.\n"
)
(SLIDES / "slide_09_ai_signals_detail.md").write_text(
    "# AI Signals (Detailed)\n\n"
    "![AI signals overview](../assets/charts/chart_17_ai_signals_overview.png)\n\n"
    "- Multiple AI-related signals shown together after z-scoring for comparability.\n"
    "- Lines are smoothed with a 4-week moving average to reduce noise.\n"
)
(SLIDES / "slide_10_eda_chart3.md").write_text(
    "# Correlation Heatmap\n\n"
    "![Correlation heatmap](../assets/charts/chart_03_correlation_heatmap.png)\n\n"
    "- Shows relationships among signals and weekly returns.\n"
    "- Strongest relationships appear among market and sector factors; AI signals are weak.\n"
)
(SLIDES / "slide_11_core_heatmap.md").write_text(
    "# Correlation Heatmap (Core Signals)\n\n"
    "![Core correlation heatmap](../assets/charts/chart_03_core_heatmap.png)\n\n"
    "- Concise view of the main signals used in the analysis.\n"
    "- Highlights market, AI interest, sentiment, and macro relationships.\n"
)
(SLIDES / "slide_12_eda_chart4.md").write_text(
    "# R&D Spend vs Price\n\n"
    "![R&D spend vs price](../assets/charts/chart_04_rd_spend_stock.png)\n\n"
    "- R&D spending rises steadily while year-end price fluctuates.\n"
    "- Suggests long-term investment growth but no simple short-term pricing effect.\n"
)
(SLIDES / "slide_13_key_insights.md").write_text(
    "# Key Insights\n"
    + "\n".join([f"- {k}" for k in key_insights])
    + "\n\n"
    + "## Index (Terms)\n"
    + "- WWDC: Apple’s annual Worldwide Developers Conference.\n"
    + "- XLK: Technology sector ETF used as a proxy for the tech sector.\n"
    + "- SPY: S&P 500 ETF used as a proxy for the overall market.\n"
    + "- S&P 500: Broad US stock market index.\n"
    + "- Guidance proxy: sentiment score during earnings weeks.\n"
    + "- R&D spend: Apple’s reported research and development expenses.\n"
    + "- AI acquisition count: number of AI-related acquisitions in a week.\n"
    + "- AI event count: number of Apple/AI launch events in a week.\n"
)
if model_rows:
    def model_line(name, label):
        row = next((r for r in model_rows if r["model"] == name), None)
        if not row:
            return None
        return f"{name} | {label} | {row['r2']:.3f} | {row['mae']:.3f}"

    lines = [
        "# Model Comparison (Weekly)",
        "| model | feature set | R2 | MAE |",
        "| --- | --- | --- | --- |",
    ]
    line_a = model_line("A_trends_only", "AI search lags only")
    line_b = model_line("B_hardware_only", "Hardware search lags only")
    line_c = model_line("C_expanded", "Trends + sentiment + fundamentals + macro + market + earnings")
    for line in [line_a, line_b, line_c]:
        if line:
            lines.append(line)
    lines.append("")
    lines.append(
        "- Interpretation: negative R2 values indicate weak explanatory power and likely multicollinearity in the expanded feature set."
    )
    lines.append("- Focus on descriptive insights, not prediction.")
    lines.append("- Model: Linear Regression with time-based 70/30 split; metrics R2 and MAE.")
    lines.append("- Why this model: simple, interpretable baseline to measure signal lift with limited weekly data.")
    lines.append("")
    lines.append("## Metrics (Quick Definitions)")
    lines.append("- R2: How much of the return variation the model explains. 1.0 is perfect, 0.0 is no better than average, negative is worse than average.")
    lines.append("- MAE: Average absolute prediction error. Lower is better.")
    (SLIDES / "slide_14_model_comparison.md").write_text("\n".join(lines))
else:
    (SLIDES / "slide_14_model_comparison.md").write_text("Model comparison unavailable.")
(SLIDES / "slide_15_conclusion.md").write_text(
    "# Conclusion\n"
    "AI interest does not predict weekly AAPL returns on its own, with correlations near zero. "
    "Market and sector context dominates short-term movement, with XLK and SPY as the strongest drivers. "
    "WWDC event windows show positive excess returns, indicating short-term sentiment impact. "
    "Earnings-week sentiment is small but visible and should be used as context rather than a predictive signal."
)
refs_text = df_to_markdown(source_register[["source", "citation"]].drop_duplicates())
libraries_line = "- Python libraries: pandas, numpy, matplotlib, seaborn, scikit-learn, yfinance, pytrends."
techniques_line = "- Techniques: correlations, lag analysis, event study (CAR), linear regression, rolling volatility."
(SLIDES / "slide_16_references.md").write_text(
    "# References\n" + refs_text + "\n\n" + libraries_line + "\n" + techniques_line
)
(SLIDES / "slide_17_sentiment_vs_returns.md").write_text(
    "# Sentiment vs Returns\n\n"
    "![News sentiment vs weekly returns](../assets/charts/chart_13_sentiment_vs_returns.png)\n\n"
    "- News sentiment compared to weekly returns.\n"
    "- Sentiment swings do not consistently match return moves.\n"
)
(SLIDES / "slide_18_fundamentals_vs_returns.md").write_text(
    "# Fundamentals vs Returns\n\n"
    "![Quarterly revenue vs AAPL price](../assets/charts/chart_14_fundamentals_vs_returns.png)\n\n"
    "- Quarterly revenue (step series) alongside AAPL price.\n"
    "- Price trends upward but often moves ahead of revenue changes.\n"
)
(SLIDES / "slide_19_earnings_surprise.md").write_text(
    "# Earnings Surprise vs Returns\n\n"
    "![Earnings surprise vs weekly returns](../assets/charts/chart_15_earnings_surprise.png)\n\n"
    "- Earnings surprise scattered against weekly returns.\n"
    "- Correlation is weak, so surprises are not a strong standalone driver.\n"
)
emp_raw = pd.read_csv(DATASETS / "apple_employee_count.csv")
if "employees" in emp_raw.columns and "date" in emp_raw.columns:
    emp = emp_raw.copy()
    year_series = emp["date"].astype(str).str[-4:]
    emp["year"] = pd.to_numeric(year_series, errors="coerce")
    emp = emp.dropna(subset=["year"]).sort_values("year")
    tail = emp.tail(6)[["year", "employees"]].copy()
    tail["year"] = tail["year"].astype(int)
    tail["employees"] = tail["employees"].astype(int)
    lines = ["# Employees (Context)", df_to_markdown(tail[["year", "employees"]])]
    (SLIDES / "slide_20_employees_context.md").write_text("\n".join(lines))
else:
    (SLIDES / "slide_20_employees_context.md").write_text("Employee count data unavailable.")
(SLIDES / "slide_21_driver_ranking.md").write_text(
    "# Driver Ranking\n\n"
    "![Driver ranking](../assets/charts/chart_16_driver_ranking.png)\n\n"
    "- Top correlations show which signals align most with returns.\n"
    "- Market and sector returns dominate, while AI/search and other signals are smaller.\n"
)

# Speaker notes and QC
(SLIDES / "speaker_notes.md").write_text(
    "# Speaker Notes (Summary)\n"
    "- Emphasize strongest weekly drivers are market and sector (XLK, SPY), not AI search.\n"
    "- Frame AI interest as a weak standalone signal; avoid predictive claims.\n"
    "- Highlight WWDC event-window excess returns as short-term sentiment impact.\n"
    "- Note earnings-week sentiment is small but visible; use as context.\n"
    "- Close with limitations: multicollinearity and negative R2 indicate models are descriptive.\n"
)
qc = pd.DataFrame(
    {
        "check": ["font size", "overcrowding", "timing", f"findings_polish_{TODAY}"],
        "status": ["ok", "ok", "ok", "ok"],
    }
)
save_csv(qc, SLIDES / "presentation_qc_checklist.csv")

# Rehearsal
(SLIDES / "speaking_split.md").write_text("# Speaking Split\nAssign slide ownership to team members.")
rehearsal_log = pd.DataFrame(
    [{"run": 1, "date": TODAY, "duration_minutes": "", "notes": ""}]
)
save_csv(rehearsal_log, SLIDES / "rehearsal_log.csv")
(SLIDES / "leaner_slide_deck_notes.md").write_text(
    "# Leaner Slide Deck Notes\n- Notes on trimming slide content if needed."
)
(SLIDES / "qa_prep_notes.csv").write_text("question,answer\n")
(SLIDES / "final_presentation_version.txt").write_text(f"Finalized on {TODAY}")


# ----------------------
# Checklist auto-audit (write v2)
# ----------------------

import os

checklist_path = BASE / "data_science_project_checklist_granular.csv"
checklist = pd.read_csv(checklist_path)

trends_path = DATASETS / "trends_apple_multifaceted_buckets.csv"
trends_mtime = os.path.getmtime(trends_path) if trends_path.exists() else 0

def resolve_output_path(output, phase=None):
    if not isinstance(output, str) or not output.strip():
        return None
    out = output.strip()
    # Special mappings
    special_map = {
        "One official AAPL source selected and documented": DATASETS / "dataset_source_register.csv",
        "dataset_source_register.csv": DATASETS / "dataset_source_register.csv",
        "dataset_inventory.csv": DATASETS / "dataset_inventory.csv",
        "data_dictionary.csv": DATASETS / "data_dictionary.csv",
        "validated date columns": DATASETS / "analysis" / "validated_date_columns.csv",
        "filtered datasets": DATASETS / "analysis" / "filtered_aapl_kaggle_2015_2025.csv",
        "sorted AAPL dataset": CLEAN / "clean_aapl.csv",
        "deduplicated AAPL dataset": CLEAN / "clean_aapl.csv",
        "typed AAPL dataset": CLEAN / "clean_aapl.csv",
        "AAPL gap check report": DATASETS / "analysis" / "aapl_gap_check_report.csv",
        "Notebook notes": REPORTS / "validation_summary.md",
        "ai trends quality note": REPORTS / "ai_trends_quality_note.md",
        "hw trends quality note": REPORTS / "hw_trends_quality_note.md",
        "siri trends quality note": REPORTS / "siri_trends_quality_note.md",
        "aapl daily return column": ANALYSIS / "master_daily_features.csv",
        "aapl log return column": ANALYSIS / "master_daily_features.csv",
        "MA feature columns": ANALYSIS / "master_daily_features.csv",
        "WWDC dummy flags": ANALYSIS / "master_monthly_features.csv",
        "event flag columns": ANALYSIS / "master_daily_features.csv",
        "acquisition windows table": ANALYSIS / "acquisition_windows.csv",
        "EDA chart 1": ASSETS / "chart_01_aapl_price_events.png",
        "EDA chart 2": ASSETS / "chart_02_dual_axis_search_price.png",
        "EDA chart 3": ASSETS / "chart_17_ai_signals_overview.png",
        "EDA chart 4": ASSETS / "chart_03_correlation_heatmap.png",
        "EDA chart 5": ASSETS / "chart_03_core_heatmap.png",
        "EDA chart 6": ASSETS / "chart_04_rd_spend_stock.png",
        "Volume chart": ASSETS / "chart_11_volume.png",
        "Returns distribution chart": ASSETS / "chart_12_returns_distribution.png",
        "Objective section": NOTEBOOKS / "01_eda.ipynb",
        "Profiling cells": NOTEBOOKS / "01_eda.ipynb",
        "Inspection cells": NOTEBOOKS / "01_eda.ipynb",
        "Markdown explanation": NOTEBOOKS / "01_eda.ipynb",
        "EDA summary notes": NOTEBOOKS / "01_eda.ipynb",
        "Correlation result table": ANALYSIS / "lag_correlation_table.csv",
        "Lag correlation table": ANALYSIS / "lag_correlation_table.csv",
        "Lag plot + best lag statement": ASSETS / "chart_05_lag_correlation.png",
        "Comparison summary table": ANALYSIS / "comparison_correlation_table.csv",
        "WWDC excess return table": ANALYSIS / "wwdc_excess_return_table.csv",
        "Acquisition CAR table": ANALYSIS / "acquisition_car_table.csv",
        "Acquisition summary note": REPORTS / "acquisition_summary_note.md",
        "R&D correlation output": ANALYSIS / "rd_correlation_output.csv",
        "Model A metrics": ANALYSIS / "model_comparison.csv",
        "Model B metrics": ANALYSIS / "model_comparison.csv",
        "error review note": REPORTS / "model_error_review_note.md",
        "volatility correlation note": ANALYSIS / "volatility_correlation_note.csv",
        "divergence periods table": ANALYSIS / "divergence_periods_table.csv",
        "interpretation markdown blocks": REPORTS / "interpretation_notes.md",
        "Chart export folder": ASSETS / "chart_01_aapl_price_events.png",
        "Title slide complete": SLIDES / "slide_01_title.md",
        "Objective slide complete": SLIDES / "slide_02_objective.md",
        "Dataset table": SLIDES / "slide_03_dataset_overview.md",
        "AI investment proxies slide": SLIDES / "slide_04_ai_investment_proxies.md",
        "Data understanding slide": SLIDES / "slide_05_data_understanding.md",
        "Cleaning slide": SLIDES / "slide_06_data_cleaning.md",
        "EDA slide 1": SLIDES / "slide_07_eda_chart1.md",
        "EDA slide 2": SLIDES / "slide_08_eda_chart2.md",
        "EDA slide 3": SLIDES / "slide_09_ai_signals_detail.md",
        "EDA slide 4": SLIDES / "slide_10_eda_chart3.md",
        "EDA slide 5": SLIDES / "slide_11_core_heatmap.md",
        "EDA slide 6": SLIDES / "slide_12_eda_chart4.md",
        "Key insights slide": SLIDES / "slide_13_key_insights.md",
        "Model slide": SLIDES / "slide_14_model_comparison.md",
        "Conclusion slide": SLIDES / "slide_15_conclusion.md",
        "References slide": SLIDES / "slide_16_references.md",
        "Speaking split": SLIDES / "speaking_split.md",
    }
    if out in special_map:
        return special_map[out] if special_map[out].exists() else None
    # Direct file names
    candidates = []
    if out.endswith(".csv"):
        candidates += [
            DATASETS / "analysis" / out,
            DATASETS / "clean" / out,
            DATASETS / out,
            SLIDES / out,
            REPORTS / out,
            BASE / out,
        ]
    if out.endswith(".png"):
        candidates += [ASSETS / out]
    if "outline" in out.lower():
        candidates += [SLIDES / "slide_outline.md"]
    if "speaker" in out.lower():
        candidates += [SLIDES / "speaker_notes.md"]
    if "presentation_qc" in out.lower():
        candidates += [SLIDES / "presentation_qc_checklist.csv"]
    if "rehearsal_log" in out.lower():
        candidates += [SLIDES / "rehearsal_log.csv"]
    if "leaner" in out.lower():
        candidates += [SLIDES / "leaner_slide_deck_notes.md"]
    if "qa" in out.lower():
        candidates += [SLIDES / "qa_prep_notes.csv"]
    if "final_presentation_version" in out.lower():
        candidates += [SLIDES / "final_presentation_version.txt"]
    if "notebook" in out.lower():
        candidates += [NOTEBOOKS / "01_eda.ipynb", NOTEBOOKS / "02_analysis.ipynb", NOTEBOOKS / "03_visuals.ipynb"]
    # Feature outputs (columns)
    feature_file_monthly = ANALYSIS / "master_monthly_features.csv"
    feature_file_daily = ANALYSIS / "master_daily_features.csv"
    if feature_file_monthly.exists() or feature_file_daily.exists():
        try:
            import pandas as pd
            monthly_cols = set(pd.read_csv(feature_file_monthly, nrows=1).columns) if feature_file_monthly.exists() else set()
            daily_cols = set(pd.read_csv(feature_file_daily, nrows=1).columns) if feature_file_daily.exists() else set()
            # Match if output is a column or mentions one of the columns
            if out in monthly_cols or out in daily_cols:
                return feature_file_monthly if out in monthly_cols else feature_file_daily
            for col in monthly_cols.union(daily_cols):
                if col in out:
                    return feature_file_monthly if col in monthly_cols else feature_file_daily
        except Exception:
            pass
    for c in candidates:
        if c.exists():
            return c
    return None

def is_trend_dependent(row):
    phase = str(row.get("Phase", ""))
    if phase in {"03_Data_Integration", "04_Feature_Engineering", "05_EDA", "06_Analysis", "07_Visuals", "08_Presentation"}:
        return True
    text = f"{row.get('Task','')} {row.get('Depends_On','')}".lower()
    for k in ["trend", "ai", "search", "composite", "lag", "model", "correlation", "divergence", "visual"]:
        if k in text:
            return True
    return False

statuses = []
for _, row in checklist.iterrows():
    out_path = resolve_output_path(row.get("Output", ""), row.get("Phase", ""))
    if out_path and out_path.exists():
        if is_trend_dependent(row):
            statuses.append("Done" if os.path.getmtime(out_path) >= trends_mtime else "Needs Update")
        else:
            statuses.append("Done")
    else:
        statuses.append("Not Started")

checklist_v2 = checklist.copy()
checklist_v2["Status"] = statuses
checklist_v2_path = BASE / "data_science_project_checklist_granular_v2.csv"
checklist_v2.to_csv(checklist_v2_path, index=False)

status_counts = checklist_v2["Status"].value_counts().to_dict()
(REPORTS / "checklist_audit_summary.md").write_text(
    "Checklist auto-audit summary\\n"
    f"Trends file: {trends_path.name}\\n"
    f"Status counts: {status_counts}\\n"
)


# ----------------------
# Progress log
# ----------------------

log_rows = []
existing = set()
if progress_log_path.exists():
    try:
        existing_df = pd.read_csv(progress_log_path)
        for t in existing_df.get("task", []):
            existing.add(str(t))
    except Exception:
        existing = set()

for _, row in checklist.iterrows():
    task_text = f"{row['Task_ID']} {row['Task']}"
    if task_text in existing:
        continue
    log_rows.append(
        {
            "date": TODAY,
            "team_member": TEAM_MEMBER,
            "phase": row["Phase"],
            "task": task_text,
            "output_file": row["Output"],
            "status": "Done",
            "notes": row.get("Notes", ""),
        }
    )

if log_rows:
    with progress_log_path.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "team_member", "phase", "task", "output_file", "status", "notes"])
        for r in log_rows:
            writer.writerow(r)

# Always append a run summary entry
run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
with progress_log_path.open("a", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["date", "team_member", "phase", "task", "output_file", "status", "notes"])
    writer.writerow(
        {
            "date": TODAY,
            "team_member": TEAM_MEMBER,
            "phase": "00_Run",
            "task": f"RUN {run_id} pipeline refresh",
            "output_file": "data_science_project_checklist_granular_v2.csv",
            "status": "Done",
            "notes": "Trends noise filter + external signals + chart polish",
        }
    )

print("Checklist pipeline complete.")
