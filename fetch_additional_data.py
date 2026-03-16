"""
Fetch additional datasets needed for AIE505 project:
- S&P 500 daily data (2018-2025)
- VIX daily data (2018-2025)
- Key events timeline (manually curated)
"""

import yfinance as yf
import pandas as pd
from pathlib import Path

DATA_DIR = Path("datasets")

# ── 1. S&P 500 ──────────────────────────────────────────────────────────────
print("Fetching S&P 500 (^GSPC)...")
sp500 = yf.download("^GSPC", start="2018-01-01", end="2025-12-31", auto_adjust=True)
sp500 = sp500[["Close"]].rename(columns={"Close": "SP500_Close"})
sp500.index.name = "Date"
sp500.to_csv(DATA_DIR / "sp500_2018_2025.csv")
print(f"  → {len(sp500)} rows saved to sp500_2018_2025.csv")

# ── 2. NASDAQ Composite ──────────────────────────────────────────────────────
print("Fetching NASDAQ (^IXIC)...")
nasdaq = yf.download("^IXIC", start="2018-01-01", end="2025-12-31", auto_adjust=True)
nasdaq = nasdaq[["Close"]].rename(columns={"Close": "NASDAQ_Close"})
nasdaq.index.name = "Date"
nasdaq.to_csv(DATA_DIR / "nasdaq_2018_2025.csv")
print(f"  → {len(nasdaq)} rows saved to nasdaq_2018_2025.csv")

# ── 3. VIX (Fear Index / Volatility) ────────────────────────────────────────
print("Fetching VIX (^VIX)...")
vix = yf.download("^VIX", start="2018-01-01", end="2025-12-31", auto_adjust=True)
vix = vix[["Close"]].rename(columns={"Close": "VIX_Close"})
vix.index.name = "Date"
vix.to_csv(DATA_DIR / "vix_2018_2025.csv")
print(f"  → {len(vix)} rows saved to vix_2018_2025.csv")

# ── 4. Key Events Timeline ───────────────────────────────────────────────────
print("Creating key events timeline...")
events = [
    # AI / Tech milestones
    ("2022-11-30", "ChatGPT Launch",          "AI_Event",      "OpenAI launches ChatGPT — public AI inflection point"),
    ("2023-02-06", "Google Bard Announced",    "AI_Event",      "Google announces Bard (Gemini predecessor)"),
    ("2023-03-14", "GPT-4 Released",           "AI_Event",      "OpenAI releases GPT-4"),
    ("2023-07-18", "Apple AI Research Paper",  "Apple_AI",      "Apple publishes first major ML research publicly"),
    ("2024-06-10", "Apple Intelligence WWDC",  "Apple_AI",      "Apple announces Apple Intelligence at WWDC 2024 — key AI Premium event"),
    ("2024-09-09", "iPhone 16 + AI Launch",    "Apple_AI",      "iPhone 16 released with Apple Intelligence features"),

    # iPhone launch cycles (September)
    ("2018-09-12", "iPhone XS Launch",         "iPhone_Launch", "Apple announces iPhone XS"),
    ("2019-09-10", "iPhone 11 Launch",         "iPhone_Launch", "Apple announces iPhone 11"),
    ("2020-10-13", "iPhone 12 Launch",         "iPhone_Launch", "Apple announces iPhone 12 (first 5G)"),
    ("2021-09-14", "iPhone 13 Launch",         "iPhone_Launch", "Apple announces iPhone 13"),
    ("2022-09-07", "iPhone 14 Launch",         "iPhone_Launch", "Apple announces iPhone 14"),
    ("2023-09-12", "iPhone 15 Launch",         "iPhone_Launch", "Apple announces iPhone 15"),

    # Market / Macro events
    ("2020-03-16", "COVID Market Crash",        "Macro",         "S&P 500 drops 12% — pandemic market crash"),
    ("2020-08-31", "AAPL Stock Split 4:1",     "AAPL_Corporate","Apple 4-for-1 stock split"),
    ("2022-03-16", "Fed Rate Hike Begins",      "Macro",         "Federal Reserve begins aggressive rate hike cycle"),
    ("2023-01-03", "AAPL Drops Below $2T",      "Macro",         "Apple market cap falls below $2 trillion"),
    ("2025-01-23", "AAPL Crosses $4T",          "AAPL_Corporate","Apple first company to reach $4 trillion market cap"),

    # Apple AI Acquisitions (selected major ones)
    ("2018-12-20", "Akonia Holographics Acq.", "Acquisition",   "Apple acquires AR lens maker Akonia Holographics"),
    ("2019-07-25", "Intel Modem Business Acq.","Acquisition",   "Apple acquires Intel's smartphone modem business for $1B"),
    ("2020-11-17", "Xnor.ai Acq.",             "Acquisition",   "Apple acquires AI edge computing startup Xnor.ai (~$200M)"),
    ("2021-01-01", "AI.Music Acq.",            "Acquisition",   "Apple acquires AI music startup AI.Music"),
    ("2023-05-01", "WaveOne Acq.",             "Acquisition",   "Apple acquires AI video compression startup WaveOne"),

    # Regulatory / Antitrust
    ("2021-09-10", "App Store Ruling",          "Regulatory",    "US court rules on Epic vs Apple App Store case"),
    ("2024-03-21", "EU DMA Compliance",         "Regulatory",    "Apple must comply with EU Digital Markets Act"),
]

events_df = pd.DataFrame(events, columns=["date", "event", "category", "description"])
events_df["date"] = pd.to_datetime(events_df["date"])
events_df = events_df.sort_values("date").reset_index(drop=True)
events_df.to_csv(DATA_DIR / "key_events_timeline.csv", index=False)
print(f"  → {len(events_df)} events saved to key_events_timeline.csv")

print("\nAll done. New files in datasets/:")
for f in sorted(DATA_DIR.glob("*.csv")):
    rows = sum(1 for _ in open(f)) - 1
    print(f"  {f.name:<45} {rows:>5} rows")
