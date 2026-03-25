"""Build multifaceted Apple trends with robust bucketed PyTrends composites.

Outputs:
- datasets/trends_apple_multifaceted.csv (legacy-compatible columns)
- datasets/trends_apple_multifaceted_buckets.csv (new bucket columns)
- datasets/trends_apple_multifaceted_term_map.csv (term diagnostics)
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, List

import pandas as pd
from pytrends.request import TrendReq

DATA_DIR = Path("datasets")
LEGACY_OUT_CSV = DATA_DIR / "trends_apple_multifaceted.csv"
BUCKET_OUT_CSV = DATA_DIR / "trends_apple_multifaceted_buckets.csv"
TERM_MAP_CSV = DATA_DIR / "trends_apple_multifaceted_term_map.csv"

TIMEFRAME = "2018-01-01 2025-12-31"
MONTH_INDEX = pd.date_range("2018-01-01", "2025-12-01", freq="MS")
# Empty geo string = Worldwide in pytrends
GEO = ""
REQUEST_TIMEOUT = (10, 25)
SLEEP_SECONDS = 2.0
MAX_RETRIES = 5
ZERO_RATIO_THRESHOLD = 0.70
COV_THRESHOLD = 2.0
SMOOTHING_WINDOW = 3
BUCKET_THRESHOLDS = {
    "ai_core_apple": (0.85, 3.0),
    "privacy_infra_ai": (0.85, 3.0),
    "ai_hardware_surface": (0.85, 3.0),
}

BUCKETS: Dict[str, List[str]] = {
    "ai_core_apple": [
        "Apple Intelligence",
        "Apple AI",
        "Apple machine learning",
        "iPhone AI",
        "iOS AI",
    ],
    "assistant_ux": [
        "Siri",
        "Siri AI",
        "Apple assistant",
        "Siri shortcuts",
        "Siri ChatGPT",
    ],
    "genai_competition": [
        "ChatGPT",
        "Google Gemini",
        "Microsoft Copilot",
        "Claude AI",
        "OpenAI",
    ],
    "ai_hardware_surface": [
        "iPhone AI",
        "iOS AI",
        "Neural Engine",
        "Apple Neural Engine",
        "Vision Pro",
    ],
    "events_launch": [
        "WWDC",
        "Apple keynote",
        "Apple event",
        "iPhone launch",
        "Apple Intelligence WWDC",
    ],
    "investor_signal": [
        "AAPL earnings",
        "Apple earnings",
        "Apple guidance",
        "AAPL stock",
        "Apple stock forecast",
    ],
    "developer_ecosystem": [
        "Xcode AI",
        "Swift Assist",
        "Apple developer AI",
        "App Intents",
        "Core ML",
    ],
    "privacy_infra_ai": [
        "Apple privacy",
        "Private Cloud Compute",
        "Apple private cloud",
        "on device AI",
        "local AI",
    ],
    "hardware_baseline": [
        "iPhone",
        "MacBook",
        "iPad",
        "AirPods",
        "Apple Watch",
    ],
    "consumer_activity": [
        "iOS update",
        "Apple Store",
        "Apple support",
        "Apple Music",
        "Apple ID",
    ],
}

LEGACY_COLUMNS = [
    "Apple",
    "Siri AI",
    "Private Cloud Compute",
    "World Knowledge Answers",
    "Apple ChatGPT",
    "Apple AI",
    "Apple Intelligence",
    "Apple Event",
    "Apple stock price",
    "iPhone",
    "MacBook",
    "Apple Vision Pro",
    "WWDC",
    "Apple Music",
    "Apple Store",
    "iOS Update",
    "AAPL earnings",
]

# Map legacy output fields to new bucket signals to preserve downstream compatibility.
LEGACY_MAP: Dict[str, List[str]] = {
    "Apple": ["consumer_activity", "hardware_baseline"],
    "Siri AI": ["assistant_ux"],
    "Private Cloud Compute": ["privacy_infra_ai"],
    "World Knowledge Answers": ["assistant_ux"],
    "Apple ChatGPT": ["genai_competition"],
    "Apple AI": ["ai_core_apple"],
    "Apple Intelligence": ["ai_core_apple"],
    "Apple Event": ["events_launch"],
    "Apple stock price": ["investor_signal"],
    "iPhone": ["hardware_baseline"],
    "MacBook": ["hardware_baseline"],
    "Apple Vision Pro": ["ai_hardware_surface"],
    "WWDC": ["events_launch"],
    "Apple Music": ["consumer_activity"],
    "Apple Store": ["consumer_activity"],
    "iOS Update": ["consumer_activity"],
    "AAPL earnings": ["investor_signal"],
}


def _sleep() -> None:
    time.sleep(SLEEP_SECONDS)


def _monthly(series: pd.Series) -> pd.Series:
    s = series.copy()
    s.index = pd.to_datetime(s.index)
    s = s.resample("MS").mean().reindex(MONTH_INDEX).fillna(0.0)
    return s


def _interest_over_time(pytrends: TrendReq, terms: List[str]) -> pd.DataFrame:
    wait = 2.0
    last_exc: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            pytrends.build_payload(kw_list=terms[:5], timeframe=TIMEFRAME, geo=GEO)
            _sleep()
            frame = pytrends.interest_over_time()
            if "isPartial" in frame.columns:
                frame = frame.drop(columns=["isPartial"])
            return frame
        except Exception as exc:
            last_exc = exc
            msg = str(exc)
            if "429" not in msg and "timed out" not in msg.lower():
                raise
            print(f"[retry {attempt}/{MAX_RETRIES}] terms={terms[:5]} err={exc}")
            time.sleep(wait)
            wait *= 1.7

    if last_exc is not None:
        raise last_exc
    return pd.DataFrame()


def _build_bucket(pytrends: TrendReq, bucket: str, terms: List[str]) -> tuple[pd.Series, List[dict], List[dict]]:
    frame = _interest_over_time(pytrends, terms)
    if frame.empty:
        raise RuntimeError(f"No data returned for bucket '{bucket}'")

    normalized_series: List[pd.Series] = []
    term_rows: List[dict] = []
    audit_rows: List[dict] = []

    for term in terms:
        if term not in frame.columns:
            term_rows.append({"bucket": bucket, "term": term, "pull_status": "dropped_missing"})
            audit_rows.append(
                {
                    "bucket": bucket,
                    "term": term,
                    "mean": 0.0,
                    "std": 0.0,
                    "cov": 0.0,
                    "zero_ratio": 1.0,
                    "status": "dropped_missing",
                    "zero_ratio_threshold": BUCKET_THRESHOLDS.get(bucket, (ZERO_RATIO_THRESHOLD, COV_THRESHOLD))[0],
                    "cov_threshold": BUCKET_THRESHOLDS.get(bucket, (ZERO_RATIO_THRESHOLD, COV_THRESHOLD))[1],
                }
            )
            continue

        series = _monthly(frame[term].astype(float))
        max_value = float(series.max())
        if max_value <= 0:
            term_rows.append({"bucket": bucket, "term": term, "pull_status": "dropped_zero"})
            audit_rows.append(
                {
                    "bucket": bucket,
                    "term": term,
                    "mean": 0.0,
                    "std": 0.0,
                    "cov": 0.0,
                    "zero_ratio": 1.0,
                    "status": "dropped_zero",
                    "zero_ratio_threshold": BUCKET_THRESHOLDS.get(bucket, (ZERO_RATIO_THRESHOLD, COV_THRESHOLD))[0],
                    "cov_threshold": BUCKET_THRESHOLDS.get(bucket, (ZERO_RATIO_THRESHOLD, COV_THRESHOLD))[1],
                }
            )
            continue

        mean_value = float(series.mean())
        std_value = float(series.std())
        cov_value = float(std_value / mean_value) if mean_value > 0 else float("inf")
        zero_ratio = float((series == 0).mean())
        zr_threshold, cov_threshold = BUCKET_THRESHOLDS.get(bucket, (ZERO_RATIO_THRESHOLD, COV_THRESHOLD))
        if zero_ratio > zr_threshold or cov_value > cov_threshold:
            term_rows.append({"bucket": bucket, "term": term, "pull_status": "dropped_noisy"})
            audit_rows.append(
                {
                    "bucket": bucket,
                    "term": term,
                    "mean": round(mean_value, 4),
                    "std": round(std_value, 4),
                    "cov": round(cov_value, 4),
                    "zero_ratio": round(zero_ratio, 4),
                    "status": "dropped_noisy",
                    "zero_ratio_threshold": zr_threshold,
                    "cov_threshold": cov_threshold,
                }
            )
            continue

        normalized = (series / max_value) * 100.0
        smoothed = normalized.rolling(SMOOTHING_WINDOW, min_periods=1).mean()
        normalized_series.append(smoothed)
        term_rows.append({"bucket": bucket, "term": term, "pull_status": "used"})
        audit_rows.append(
            {
                "bucket": bucket,
                "term": term,
                "mean": round(mean_value, 4),
                "std": round(std_value, 4),
                "cov": round(cov_value, 4),
                "zero_ratio": round(zero_ratio, 4),
                "status": "used",
                "zero_ratio_threshold": zr_threshold,
                "cov_threshold": cov_threshold,
            }
        )

    if not normalized_series:
        raise RuntimeError(f"No usable terms after filtering for bucket '{bucket}'")

    bucket_series = pd.concat(normalized_series, axis=1).mean(axis=1).round(2)
    bucket_series.name = bucket

    nonzero_ratio = round(float((bucket_series > 0).mean()), 4)
    std_value = round(float(bucket_series.std()), 4)
    used_terms = sum(1 for r in term_rows if r["pull_status"] == "used")

    for row in term_rows:
        row["num_terms_requested"] = len(terms)
        row["num_terms_used"] = used_terms
        row["nonzero_ratio"] = nonzero_ratio
        row["std"] = std_value

    return bucket_series, term_rows, audit_rows


def _build_legacy_frame(bucket_frame: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({"date": bucket_frame["date"]})
    for col in LEGACY_COLUMNS:
        mapped = LEGACY_MAP[col]
        out[col] = bucket_frame[mapped].mean(axis=1).round(2)
    return out


def build() -> None:
    pytrends = TrendReq(hl="en-US", tz=180, timeout=REQUEST_TIMEOUT)

    bucket_series_list: List[pd.Series] = []
    term_rows: List[dict] = []
    audit_rows: List[dict] = []

    for bucket, terms in BUCKETS.items():
        print(f"Building bucket: {bucket} ({', '.join(terms[:5])})")
        try:
            series, rows, audit = _build_bucket(pytrends, bucket, terms[:5])
            bucket_series_list.append(series)
            term_rows.extend(rows)
            audit_rows.extend(audit)
        except Exception as exc:
            print(f"[warn] bucket_failed: {bucket} err={exc}")
            failed_series = pd.Series(0.0, index=MONTH_INDEX, name=bucket)
            bucket_series_list.append(failed_series)
            for term in terms[:5]:
                term_rows.append(
                    {
                        "bucket": bucket,
                        "term": term,
                        "pull_status": "bucket_failed",
                        "num_terms_requested": len(terms[:5]),
                        "num_terms_used": 0,
                        "nonzero_ratio": 0.0,
                        "std": 0.0,
                    }
                )
                audit_rows.append(
                    {
                        "bucket": bucket,
                        "term": term,
                        "mean": 0.0,
                        "std": 0.0,
                        "cov": 0.0,
                        "zero_ratio": 1.0,
                        "status": "bucket_failed",
                        "zero_ratio_threshold": BUCKET_THRESHOLDS.get(bucket, (ZERO_RATIO_THRESHOLD, COV_THRESHOLD))[0],
                        "cov_threshold": BUCKET_THRESHOLDS.get(bucket, (ZERO_RATIO_THRESHOLD, COV_THRESHOLD))[1],
                    }
                )
        _sleep()

    bucket_frame = pd.concat(bucket_series_list, axis=1).sort_index()
    bucket_frame.index.name = "date"
    bucket_frame = bucket_frame.reset_index()
    bucket_frame = bucket_frame[["date", *BUCKETS.keys()]]

    # Zero-rate audit per bucket (share of months with value == 0)
    zero_audit = []
    for col in BUCKETS.keys():
        series = bucket_frame[col].astype(float)
        zero_rate = float((series == 0).mean())
        zero_audit.append({"bucket": col, "zero_rate": round(zero_rate, 4)})
    pd.DataFrame(zero_audit).to_csv(DATA_DIR / "trends_bucket_zero_audit.csv", index=False)

    legacy_frame = _build_legacy_frame(bucket_frame)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    bucket_frame.to_csv(BUCKET_OUT_CSV, index=False)
    legacy_frame.to_csv(LEGACY_OUT_CSV, index=False)
    pd.DataFrame(term_rows).to_csv(TERM_MAP_CSV, index=False)
    pd.DataFrame(audit_rows).to_csv(DATA_DIR / "trends_term_noise_audit.csv", index=False)

    print(f"Saved: {BUCKET_OUT_CSV}")
    print(f"Saved: {LEGACY_OUT_CSV}")
    print(f"Saved: {TERM_MAP_CSV}")


if __name__ == "__main__":
    build()
