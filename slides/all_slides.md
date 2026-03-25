# All Slides

---

# AI Signals in Context
## How AI, Markets, and Fundamentals Relate to AAPL

| Name | Student ID | Department |
| --- | --- | --- |
| Kudomo-Abasi Ekpo | TBD-001 | TBD |
| Solomon (Skywalker) | TBD-002 | TBD |
| Dovlet Rustemov | TBD-003 | TBD |

---

# Objective
- Why this dataset: Kaggle AAPL prices provide a long, clean daily series aligned with public AI interest data.
- Assess whether AI search interest adds explanatory power for AAPL returns alongside market/sector, macro, sentiment, and fundamentals.
- Question: Does AI search interest explain AAPL weekly returns after controlling for market/sector, macro, sentiment, and fundamentals?
- Quantify relationships via correlations, lag checks, and event-window comparisons.
- Compare simple trend-only models against expanded feature sets to test explanatory lift.
- Use Kaggle AAPL prices as the primary dataset and align all signals to weekly returns.

---

# Dataset Overview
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

---

# Data Understanding
- Numerical: prices, returns, volatility, macro rates, sentiment scores.
- Counts and volume: trading volume, sentiment event count.
- Categorical flags: events, earnings-week, divergence.
- Datetime: daily inputs aligned to weekly features.
- Full feature dictionary: `datasets/data_dictionary.csv`.

---

# Data Cleaning
| issue | dataset | fix |
| --- | --- | --- |
| Kaggle Excel format | AAPL | Standardize columns and convert to CSV. |
| Noisy Trends terms | Trends | Noise filter plus 3-month rolling smoothing. |
| Monthly/quarterly vs weekly mismatch | Trends/Fundamentals | Forward-fill to weekly. |
| Missing values | Sentiment/Fundamentals | Zero-fill sentiment gaps; forward-fill fundamentals. |
| Undisclosed acquisition values | Acquisitions | Set to NaN. |

---

# AAPL Price and Events

![AAPL price with key events](../assets/charts/chart_01_aapl_price_events.png)

- AAPL price trend with key Apple and macro events marked.
- Links announcements and shocks to changes in price momentum and volatility.

---

# AI Search Interest vs AAPL Price

![AI search interest vs AAPL price](../assets/charts/chart_02_dual_axis_search_price.png)

- AI search interest plotted against AAPL price.
- Lines move independently most of the time, indicating weak co-movement.

---

# Correlation Heatmap

![Correlation heatmap](../assets/charts/chart_03_correlation_heatmap.png)

- Shows relationships among signals and weekly returns.
- Strongest relationships appear among market and sector factors; AI signals are weak.

---

# R&D Spend vs Price

![R&D spend vs price](../assets/charts/chart_04_rd_spend_stock.png)

- R&D spending rises steadily while year-end price fluctuates.
- Suggests long-term investment growth but no simple short-term pricing effect.

---

# Key Insights
- Strongest weekly drivers: `xlk_weekly_return` 0.801, `spy_weekly_return` 0.712.
- AI interest is weak: AI search vs returns correlation -0.078 (near zero).
- Earnings-week sentiment (guidance proxy): correlation 0.128.
- Event study highlight (WWDC): excess returns 22.85% (30d), 22.01% (60d), 5.82% (90d).
- R&D vs year-end close correlation: 0.897.

---

# Model Comparison (Weekly)
| model | feature set | R2 | MAE |
| --- | --- | --- | --- |
| A_trends_only | AI search lags only | -0.304 | 0.028 |
| B_hardware_only | Hardware search lags only | -0.010 | 0.023 |
| C_expanded | Trends + sentiment + fundamentals + macro + market + earnings | -68.192 | 0.220 |

- Interpretation: negative R2 values indicate weak explanatory power and likely multicollinearity in the expanded feature set.
- Focus on descriptive insights, not prediction.
- Model: Linear Regression with time-based 70/30 split; metrics R2 and MAE.
- Why this model: simple, interpretable baseline to measure signal lift with limited weekly data.

---

# Conclusion
AI interest does not predict weekly AAPL returns on its own, with correlations near zero. Market and sector context dominates short-term movement, with XLK and SPY as the strongest drivers. WWDC event windows show positive excess returns, indicating short-term sentiment impact. Earnings-week sentiment is small but visible and should be used as context rather than a predictive signal.

---

# References
| source | citation |
| --- | --- |
| Kaggle (10-year daily AAPL prices) | Kaggle |
| Yahoo Finance (^GSPC) via yfinance | yfinance |
| Yahoo Finance (^IXIC) via yfinance | yfinance |
| Yahoo Finance (^VIX) via yfinance | yfinance |
| Google Trends via pytrends | pytrends |
| Google Trends via pytrends (bucketed composites) | pytrends |
| Macrotrends (AAPL fundamentals) | Macrotrends |
| GDELT 2.1 (events AvgTone) | GDELT |
| FRED (DFF, DGS2, DGS10, CPIAUCSL, DTWEXBGS) | FRED |
| Yahoo Finance (SPY) via yfinance | yfinance |
| Yahoo Finance (XLK) via yfinance | yfinance |
| Yahoo Finance (AAPL earnings) via yfinance | yfinance |
| Macrotrends (Apple employees) | Macrotrends |
| Wikipedia (curated) | Wikipedia |
| Apple Annual Reports / Macrotrends | Apple reports |
| Manual curation | manual |

- Python libraries: pandas, numpy, matplotlib, seaborn, scikit-learn, yfinance, pytrends.
- Techniques: correlations, lag analysis, event study (CAR), linear regression, rolling volatility.

---

# Sentiment vs Returns

![News sentiment vs weekly returns](../assets/charts/chart_13_sentiment_vs_returns.png)

- News sentiment compared to weekly returns.
- Sentiment swings do not consistently match return moves.

---

# Fundamentals vs Returns

![Quarterly revenue vs AAPL price](../assets/charts/chart_14_fundamentals_vs_returns.png)

- Quarterly revenue (step series) alongside AAPL price.
- Price trends upward but often moves ahead of revenue changes.

---

# Earnings Surprise vs Returns

![Earnings surprise vs weekly returns](../assets/charts/chart_15_earnings_surprise.png)

- Earnings surprise scattered against weekly returns.
- Correlation is weak, so surprises are not a strong standalone driver.

---

# Employees (Context)
| year | employees |
| --- | --- |
| 2020 | 147000 |
| 2021 | 154000 |
| 2022 | 164000 |
| 2023 | 161000 |
| 2024 | 164000 |
| 2025 | 166000 |

---

# Driver Ranking

![Driver ranking](../assets/charts/chart_16_driver_ranking.png)

- Top correlations show which signals align most with returns.
- Market and sector returns dominate, while AI/search and other signals are smaller.
