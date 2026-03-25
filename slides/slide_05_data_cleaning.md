# Data Cleaning
| issue | dataset | fix |
| --- | --- | --- |
| Kaggle Excel format | AAPL | Standardize columns and convert to CSV. |
| Noisy Trends terms | Trends | Noise filter plus 3-month rolling smoothing. |
| Monthly/quarterly vs weekly mismatch | Trends/Fundamentals | Forward-fill to weekly. |
| Missing values | Sentiment/Fundamentals | Zero-fill sentiment gaps; forward-fill fundamentals. |
| Undisclosed acquisition values | Acquisitions | Set to NaN. |
