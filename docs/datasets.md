# Dataset Reference Sheet

All files live in `datasets/`. Research window: **2018–2025** (focus: 2020–2024).

---

## Active Datasets

### 1. AAPL Daily Stock Price (Primary — Kaggle)
| Field | Value |
|-------|-------|
| File | `aapl_kaggle_2015_2025.csv` |
| Source | Kaggle (10‑year daily AAPL prices, 2015–2025) |
| Rows | ~1,830 (2018–2025 subset) |
| Columns | Date, Close, High, Low, Open, Volume |
| Period | Jan 2018 – Dec 2025 |
| Role | **Primary outcome variable** — what we are trying to explain |

> Note: Converted from Kaggle Excel to CSV and standardized column names.

---

### 2. S&P 500 Daily Price
| Field | Value |
|-------|-------|
| File | `sp500_2018_2025.csv` |
| Source | Yahoo Finance (`^GSPC`) |
| Rows | ~2,010 |
| Columns | Date, SP500_Close |
| Role | Market benchmark — separates Apple-specific moves from broad market moves |

---

### 3. NASDAQ Daily Price
| Field | Value |
|-------|-------|
| File | `nasdaq_2018_2025.csv` |
| Source | Yahoo Finance (`^IXIC`) |
| Rows | ~2,010 |
| Columns | Date, NASDAQ_Close |
| Role | Tech sector benchmark |

---

### 4. VIX (Volatility Index)
| Field | Value |
|-------|-------|
| File | `vix_2018_2025.csv` |
| Source | Yahoo Finance (`^VIX`) |
| Rows | ~2,010 |
| Columns | Date, VIX_Close |
| Role | Measures market fear/volatility — supports Objective 7 (volatility clustering) |

---

### 5. Google Trends — AI Search Interest
| Field | Value |
|-------|-------|
| File | `trends_apple_ai_intelligence.csv` |
| Source | Google Trends via `pytrends` |
| Rows | 96 (monthly, Jan 2018 – Dec 2025) |
| Columns | date, Apple Intelligence, Apple AI |
| Role | Core alternative data — measures public AI curiosity (Objectives 1, 3, 6, 8) |

---

### 6. Google Trends — Siri AI & ChatGPT
| Field | Value |
|-------|-------|
| File | `trends_siri_ai.csv` |
| Source | Google Trends via `pytrends` |
| Rows | 96 (monthly) |
| Columns | date, Siri AI, ChatGPT |
| Role | Competitor/context AI interest — shows ChatGPT's impact on Apple's AI narrative |

---

### 7. Google Trends — Hardware Baseline
| Field | Value |
|-------|-------|
| File | `trends_hardware_baseline.csv` |
| Source | Google Trends via `pytrends` |
| Rows | 96 (monthly) |
| Columns | date, iPhone, MacBook |
| Role | **Comparison baseline** — Objective 6: AI searches vs hardware searches as predictors |

---

### 8. Apple AI Acquisitions
| Field | Value |
|-------|-------|
| File | `apple_acquisitions_ai.csv` |
| Source | Wikipedia list of Apple acquisitions (curated) |
| Rows | 22 |
| Columns | Date, Company, Business, Country, Value (USD), Derived products, is_ai_related |
| Role | Event data — Objective 5: financial impact of AI acquisitions on stock |

---

### 9. Apple R&D Spending
| Field | Value |
|-------|-------|
| File | `apple_rd_spending.csv` |
| Source | Apple Annual Reports / Macrotrends |
| Rows | 10 (annual, 2015–2024) |
| Columns | fiscal_year, rd_spending_billions, revenue_billions, report_date, rd_pct_of_revenue |
| Role | Objective 4: correlate R&D growth with AI-driven market performance |

---

### 10. Key Events Timeline
| Field | Value |
|-------|-------|
| File | `key_events_timeline.csv` |
| Source | Manually curated |
| Rows | 24 |
| Columns | date, event, category, description |
| Categories | AI_Event, Apple_AI, iPhone_Launch, Acquisition, Macro, Regulatory, AAPL_Corporate |
| Role | Anchors all charts to real-world events — critical for presentation visuals |

---

## Archive (Not Used in Analysis)

Located in `datasets/archive/`. These were the original Kaggle CSVs considered early in the project. The 2015–2025 Kaggle file is now promoted to the primary AAPL source.

| Folder | Original Source |
|--------|----------------|
| `apple-1980-2021/` | Kaggle: meetnagadia/apple-stock-price-from-19802021 |
| `apple-2015-2025/` | Kaggle: yousufshah/10-year-daily-stock-data-of-apple-2015-to-2025 (promoted to primary) |
| `apple-aapl-historical/` | Kaggle: tarunpaparaju/apple-aapl-historical-stock-data |

---

## Data Merging Strategy

For the main analysis notebook, datasets will be merged on `Date` using a **left join** from AAPL stock prices:

```
AAPL (daily) ← left join → S&P500, NASDAQ, VIX  (daily, same index)
AAPL (daily) ← left join → Google Trends         (monthly → forward-fill to daily)
AAPL (daily) ← left join → Key Events            (flagged as binary columns)
R&D Spending               (annual → used separately for Objective 4)
Acquisitions               (event dates → flagged as binary columns)
```
