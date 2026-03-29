# Dataset Overview
- Why this dataset: Kaggle AAPL prices give a long, clean daily price history that matches public AI interest data.
- Problem type: time-series regression on weekly AAPL returns.
- AI search is one of multiple signal families: market/sector, macro, sentiment, fundamentals.

| file | source | time_range | frequency | citation | role | rows | columns |
| --- | --- | --- | --- | --- | --- | --- | --- |
| aapl_kaggle_2015_2025.csv | Kaggle (10-year daily AAPL prices) | 2015-01-01 to 2025-04-11 | daily | Kaggle | primary outcome | 1830 | 6 |
| sp500_2018_2025.csv | Yahoo Finance (^GSPC) via yfinance | 2018-01-01 to 2025-12-31 | daily | yfinance | benchmark | 2010 | 2 |
| nasdaq_2018_2025.csv | Yahoo Finance (^IXIC) via yfinance | 2018-01-01 to 2025-12-31 | daily | yfinance | benchmark | 2010 | 2 |
| vix_2018_2025.csv | Yahoo Finance (^VIX) via yfinance | 2018-01-01 to 2025-12-31 | daily | yfinance | volatility | 2010 | 2 |
| trends_apple_ai_intelligence.csv | Google Trends via pytrends | 2018-01-01 to 2025-12-31 | monthly | pytrends | ai interest | 96 | 3 |
| trends_siri_ai.csv | Google Trends via pytrends | 2018-01-01 to 2025-12-31 | monthly | pytrends | context | 96 | 3 |
| trends_hardware_baseline_cleaned.csv | Google Trends via pytrends | 2018-01-01 to 2025-12-31 | monthly | pytrends | baseline | 96 | 3 |
| trends_apple_multifaceted_buckets.csv | Google Trends via pytrends (bucketed composites) | 2018-01-01 to 2025-12-31 | monthly | pytrends | primary AI interest signal | 96 | 11 |
| apple_fundamentals_quarterly.csv | Macrotrends (AAPL fundamentals) | 2011-01-01 to 2025-12-31 | quarterly | Macrotrends | fundamentals | 57 | 7 |
| apple_ai_news_sentiment_monthly.csv | GDELT 2.1 (events AvgTone) | 2018-01-01 to 2025-12-31 | monthly | GDELT | news sentiment | 96 | 3 |
| apple_ai_news_sentiment_weekly.csv | GDELT 2.1 (events AvgTone) | 2018-01-01 to 2025-12-31 | weekly | GDELT | news sentiment weekly | 413 | 3 |
| fred_macro_series.csv | FRED (DFF, DGS2, DGS10, CPIAUCSL, DTWEXBGS) | 2018-01-01 to 2025-12-31 | varies (daily/monthly) | FRED | macro controls | 2922 | 6 |
| spy_2018_2025.csv | Yahoo Finance (SPY) via yfinance | 2018-01-01 to 2025-12-31 | daily | yfinance | market control | 2010 | 3 |
| xlk_2018_2025.csv | Yahoo Finance (XLK) via yfinance | 2018-01-01 to 2025-12-31 | daily | yfinance | sector control | 2010 | 3 |
| aapl_earnings_surprise.csv | Yahoo Finance (AAPL earnings) via yfinance | 2018-01-01 to 2025-12-31 | quarterly | yfinance | earnings surprise | 25 | 5 |
| apple_employee_count.csv | Macrotrends (Apple employees) | 2010-01-01 to 2025-12-31 | annual | Macrotrends | context | 15 | 2 |
| apple_acquisitions_ai.csv | Wikipedia (curated) | 2018-01-01 to 2025-12-31 | event | Wikipedia | event data | 22 | 7 |
| apple_rd_spending.csv | Apple Annual Reports / Macrotrends | 2015-01-01 to 2024-12-31 | annual | Apple reports | annual fundamentals | 10 | 5 |
| key_events_timeline.csv | Manual curation | 2018-01-01 to 2025-12-31 | event | manual | event anchors | 24 | 4 |
| apple_ai_investment_proxies.csv | Apple Annual Reports / Macrotrends + Wikipedia + Manual | 2015-09-30 to 2026-01-29 | mixed (annual + event) | Apple reports / Wikipedia / manual | AI investment proxies | 29 | 6 |