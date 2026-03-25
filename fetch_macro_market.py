#!/usr/bin/env python3
"""
Fetch macro and market controls:
- FRED series: DFF, DGS2, DGS10, CPIAUCSL, DTWEXBGS
- SPY and XLK daily prices via yfinance
"""
from pathlib import Path
from io import StringIO
import pandas as pd
import requests
import yfinance as yf

DATA_DIR = Path("datasets")
DATA_DIR.mkdir(exist_ok=True)

FRED_SERIES = ["DFF", "DGS2", "DGS10", "CPIAUCSL", "DTWEXBGS"]
START = "2018-01-01"
END = "2025-12-31"


def fetch_fred_series(series_id: str) -> pd.DataFrame:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    df = pd.read_csv(StringIO(resp.text))
    df.columns = ["date", series_id]
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df[series_id] = pd.to_numeric(df[series_id].replace(".", pd.NA), errors="coerce")
    return df


def fetch_fred_bundle() -> Path:
    frames = []
    for sid in FRED_SERIES:
        frames.append(fetch_fred_series(sid))
    out = frames[0]
    for f in frames[1:]:
        out = out.merge(f, on="date", how="outer")
    out = out.sort_values("date")
    out = out[(out["date"] >= START) & (out["date"] <= END)]
    out_path = DATA_DIR / "fred_macro_series.csv"
    out.to_csv(out_path, index=False)
    return out_path


def fetch_market_etf(ticker: str) -> Path:
    df = yf.download(ticker, start=START, end=END, auto_adjust=True)
    df = df[["Close", "Volume"]].reset_index()
    df.columns = ["date", f"{ticker}_close", f"{ticker}_volume"]
    out_path = DATA_DIR / f"{ticker.lower()}_2018_2025.csv"
    df.to_csv(out_path, index=False)
    return out_path


def main() -> None:
    fred_path = fetch_fred_bundle()
    spy_path = fetch_market_etf("SPY")
    xlk_path = fetch_market_etf("XLK")
    print(f"Saved: {fred_path}")
    print(f"Saved: {spy_path}")
    print(f"Saved: {xlk_path}")


if __name__ == "__main__":
    main()
