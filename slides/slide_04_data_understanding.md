# Data Understanding
- Numerical: prices, returns, volatility, macro rates, sentiment scores.
- Counts and volume: trading volume, sentiment event count.
- Categorical flags: events, earnings-week, divergence.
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
