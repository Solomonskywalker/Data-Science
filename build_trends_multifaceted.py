"""Build multifaceted Apple trends with blended multi-term PyTrends queries.

This replaces rigid single-keyword columns with blended interest from multiple
related terms per theme.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, List

import pandas as pd
from pytrends.request import TrendReq

DATA_DIR = Path("datasets")
OUT_CSV = DATA_DIR / "trends_apple_multifaceted.csv"
TERM_MAP_CSV = DATA_DIR / "trends_apple_multifaceted_term_map.csv"

TIMEFRAME = "2018-01-01 2025-12-31"
GEO = "US"
REQUEST_TIMEOUT = (10, 25)
SLEEP_SECONDS = 2.0
MAX_RETRIES = 4

# Legacy-friendly columns, but each built from a keyword blend.
THEMES: Dict[str, List[str]] = {
    "Apple": ["Apple", "Apple Inc", "Apple products"],
    "Siri AI": ["Siri", "Siri AI", "Apple assistant"],
    "Private Cloud Compute": ["Private Cloud Compute", "Apple Private Cloud Compute", "Apple cloud AI"],
    "World Knowledge Answers": ["World Knowledge Answers", "Siri answers", "Apple AI answers"],
    "Apple ChatGPT": ["Apple ChatGPT", "ChatGPT on iPhone", "OpenAI Apple"],
    "Apple AI": ["Apple AI", "Apple artificial intelligence", "Apple machine learning"],
    "Apple Intelligence": ["Apple Intelligence", "Apple Intelligence features", "Apple AI features"],
    "Apple Event": ["Apple event", "Apple keynote", "WWDC"],
    "Apple stock price": ["Apple stock", "AAPL", "Apple stock price"],
    "iPhone": ["iPhone", "iPhone release", "new iPhone"],
    "MacBook": ["MacBook", "MacBook Pro", "MacBook Air"],
    "Apple Vision Pro": ["Apple Vision Pro", "Vision Pro", "Apple headset"],
    "WWDC": ["WWDC", "Apple developer conference", "Apple keynote June"],
    "Apple Music": ["Apple Music", "Apple music subscription", "music app Apple"],
    "Apple Store": ["Apple Store", "Apple store near me", "Apple retail store"],
    "iOS Update": ["iOS update", "iOS beta", "Apple software update"],
    "AAPL earnings": ["AAPL earnings", "Apple earnings", "Apple quarterly results"],
}


def _sleep() -> None:
    time.sleep(SLEEP_SECONDS)


def _monthly(series: pd.Series) -> pd.Series:
    s = series.copy()
    s.index = pd.to_datetime(s.index)
    return s.resample("MS").mean().fillna(0)


def _interest_over_time(pytrends: TrendReq, terms: List[str]) -> pd.DataFrame:
    wait = 2.0
    last_exc: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            pytrends.build_payload(kw_list=terms, timeframe=TIMEFRAME, geo=GEO)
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
            print(f"[retry {attempt}/{MAX_RETRIES}] terms={terms} err={exc}")
            time.sleep(wait)
            wait *= 1.8

    if last_exc is not None:
        raise last_exc
    return pd.DataFrame()


def _blend_theme(pytrends: TrendReq, theme: str, terms: List[str]) -> pd.Series:
    frame = _interest_over_time(pytrends, terms)
    if frame.empty:
        raise RuntimeError(f"No data returned for theme '{theme}'")

    normalized: List[pd.Series] = []
    for term in terms:
        if term not in frame.columns:
            continue
        s = _monthly(frame[term].astype(float))
        mx = float(s.max())
        if mx <= 0:
            continue
        normalized.append((s / mx) * 100.0)

    if not normalized:
        raise RuntimeError(f"All terms were zero for theme '{theme}'")

    out = pd.concat(normalized, axis=1).mean(axis=1).round(2)
    out.name = theme
    return out


def build() -> None:
    pytrends = TrendReq(hl="en-US", tz=180, timeout=REQUEST_TIMEOUT)

    series_by_theme: List[pd.Series] = []
    term_rows = []

    for theme, terms in THEMES.items():
        use_terms = terms[:5]  # Google Trends kw_list max is 5.
        print(f"Building theme: {theme} ({', '.join(use_terms)})")
        s = _blend_theme(pytrends, theme, use_terms)
        series_by_theme.append(s)
        term_rows.append(
            {
                "theme": theme,
                "terms_used": " | ".join(use_terms),
                "num_terms": len(use_terms),
            }
        )
        _sleep()

    out = pd.concat(series_by_theme, axis=1).sort_index()
    out.index.name = "date"
    out = out.reset_index()
    out = out[["date", *THEMES.keys()]]

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False)
    pd.DataFrame(term_rows).to_csv(TERM_MAP_CSV, index=False)

    print(f"Saved: {OUT_CSV}")
    print(f"Saved: {TERM_MAP_CSV}")


if __name__ == "__main__":
    build()
