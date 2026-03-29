# Data Understanding
- Numerical: prices, returns, volatility, macro rates, sentiment scores.
- Counts and volume: trading volume, sentiment event count.
- Categorical flags: events, earnings-week, divergence.
- AI investment proxies in master weekly: `rd_spend_usd`, `ai_acquisition_count`, `ai_acquisition_amount_usd`, `ai_event_count`.
- Datetime: daily inputs aligned to weekly features.
- Full feature dictionary: `datasets/data_dictionary.csv`.

## Primary Dataset (AAPL) — Key Columns
| column | type | meaning |
| --- | --- | --- |
| date | date | Trading date (daily) |
| open | numeric | Opening price |
| high | numeric | Daily high price |
| low | numeric | Daily low price |
| close | numeric | Closing price |
| volume | integer | Shares traded |

- Coverage: 2018-01-02 to 2025-04-11 (1830 rows).

## Sample Rows (First 4)
| date | open | high | low | close | volume |
| --- | --- | --- | --- | --- | --- |
| 2018-01-02 | 39.99 | 40.49 | 39.77 | 40.48 | 102223600 |
| 2018-01-03 | 40.54 | 41.02 | 40.41 | 40.47 | 118071600 |
| 2018-01-04 | 40.55 | 40.76 | 40.44 | 40.66 | 89738400 |
| 2018-01-05 | 40.76 | 41.21 | 40.67 | 41.12 | 94640000 |

## Master Weekly Dataset (Merged Features)
- Weekly merged dataset used for correlations, driver ranking, and models.
- Coverage: 2018-01-05 to 2025-04-11 (380 rows, 55 columns).

| column |
| --- |
| date |
| close |
| volume |
| aapl_weekly_return |
| sp500_weekly_return |
| nasdaq_weekly_return |
| vix_weekly_avg |
| spy_weekly_return |
| xlk_weekly_return |
| ... |
| apple_intelligence |
| apple_ai |
| siri_ai |
| chatgpt |
| hardware_baseline |
| consumer_activity |
| ... |
| news_sentiment_avg_tone |
| news_sentiment_event_count |
| news_sentiment_weekly_avg_tone |
| news_sentiment_weekly_event_count |
| ... |
| rd_spend_usd |
| ai_acquisition_count |
| ai_acquisition_amount_usd |
| ai_event_count |
| ... |
| total_revenue_quarterly |
| services_revenue_quarterly |
| iphone_revenue_quarterly |
| gross_profit_quarterly |
| total_revenue_ttm |
| total_revenue_yoy_growth |
| ... |
| eps_actual |
| eps_estimate |
| eps_surprise |
| eps_surprise_pct |
| ... |
| dff |
| dgs2 |
| dgs10 |
| cpiaucsl |
| dtwexbgs |
