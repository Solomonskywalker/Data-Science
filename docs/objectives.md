# Project Objectives — Mapped to Data & Methods

**Project Title:** The AI Premium: How Artificial Intelligence Trends Drive Apple (AAPL) Stock Performance

**Research Window:** 2018–2025 | **Primary Focus:** 2020–2024

---

## The 8 Objectives

### Objective 1 — Google Trends as Leading Indicator

> Do Google Search Trends for "Apple AI" act as a leading indicator for AAPL stock price movements?


| Item                 | Detail                                                            |
| -------------------- | ----------------------------------------------------------------- |
| **Datasets**         | `trends_apple_ai_intelligence.csv`, `aapl_yfinance_2018_2025.csv` |
| **Method**           | Cross-correlation analysis with time lags (1–12 months)           |
| **Visual**           | Dual-axis line chart: search interest vs. closing price           |
| **Expected finding** | Search spikes precede price movement by 1–3 months                |


---

### Objective 2 — Quantify the "AI Premium"

> How much did Apple's market valuation shift following the Apple Intelligence announcement (WWDC Jun 2024)?


| Item                 | Detail                                                                         |
| -------------------- | ------------------------------------------------------------------------------ |
| **Datasets**         | `aapl_yfinance_2018_2025.csv`, `key_events_timeline.csv`                       |
| **Method**           | Event study — compare AAPL returns 30/60/90 days before vs. after Jun 10, 2024 |
| **Visual**           | Annotated price chart with event marker                                        |
| **Expected finding** | Measurable % premium post-announcement vs. S&P 500 baseline                    |


---

### Objective 3 — Optimal Time-Lag Calculation

> What is the delay (in months) between consumer curiosity spikes and market volume surges?


| Item                 | Detail                                                            |
| -------------------- | ----------------------------------------------------------------- |
| **Datasets**         | `trends_apple_ai_intelligence.csv`, `aapl_yfinance_2018_2025.csv` |
| **Method**           | Rolling cross-correlation / lag analysis                          |
| **Visual**           | Correlation bar chart across lag values 0–12 months               |
| **Expected finding** | Peak correlation at lag = N months                                |


---

### Objective 4 — R&D Spending vs. Market Performance

> Does Apple's R&D spending growth correlate with its AI-driven market performance?


| Item                 | Detail                                                          |
| -------------------- | --------------------------------------------------------------- |
| **Datasets**         | `apple_rd_spending.csv`, `aapl_yfinance_2018_2025.csv`          |
| **Method**           | Annual correlation; overlay R&D spend with year-end stock price |
| **Visual**           | Bar + line combo chart (R&D spend bars, stock price line)       |
| **Expected finding** | R&D spending accelerates in 2022–2024 alongside price growth    |


---

### Objective 5 — AI Acquisition Impact

> What is the financial impact of Apple's AI startup acquisitions on long-term stock price stability?


| Item                 | Detail                                                              |
| -------------------- | ------------------------------------------------------------------- |
| **Datasets**         | `apple_acquisitions_ai.csv`, `aapl_yfinance_2018_2025.csv`          |
| **Method**           | Event study — 30-day price window around each acquisition date      |
| **Visual**           | Timeline chart with acquisition markers on price chart              |
| **Expected finding** | Acquisitions cluster in 2018–2021 as Apple builds AI infrastructure |


---

### Objective 6 — AI Searches vs. Hardware Searches as Predictors

> Does "Apple AI" search interest predict AAPL returns better than "iPhone" search interest?


| Item                 | Detail                                                                                            |
| -------------------- | ------------------------------------------------------------------------------------------------- |
| **Datasets**         | `trends_apple_ai_intelligence.csv`, `trends_hardware_baseline.csv`, `aapl_yfinance_2018_2025.csv` |
| **Method**           | Linear regression: two models — AI predictors vs. hardware predictors; compare R²                 |
| **Visual**           | Scatter plots with regression lines; R² comparison table                                          |
| **Expected finding** | AI searches gain more predictive power post-2022                                                  |


---

### Objective 7 — AI Hype and Volatility Clustering

> How does AI-related search "hype" affect AAPL's volatility and risk profile?


| Item                 | Detail                                                                                 |
| -------------------- | -------------------------------------------------------------------------------------- |
| **Datasets**         | `trends_apple_ai_intelligence.csv`, `aapl_yfinance_2018_2025.csv`, `vix_2018_2025.csv` |
| **Method**           | Rolling 30-day volatility (std of returns); correlate with search spikes               |
| **Visual**           | Volatility chart with VIX overlay and search interest band                             |
| **Expected finding** | Hype periods show elevated short-term volatility followed by trend confirmation        |


---

### Objective 8 — Search-to-Value Divergences

> Where did high public AI interest fail to translate into market gains for Apple?


| Item                 | Detail                                                                             |
| -------------------- | ---------------------------------------------------------------------------------- |
| **Datasets**         | `trends_apple_ai_intelligence.csv`, `aapl_yfinance_2018_2025.csv`                  |
| **Method**           | Identify periods where search interest is high but returns are flat/negative       |
| **Visual**           | Divergence chart — highlight gap zones between interest and price                  |
| **Expected finding** | 2023 early months — high ChatGPT interest but Apple not yet delivering AI products |


---

## Recommended Presentation Focus (15-min constraint)

Cover **Objectives 1, 2, 4, and 6** as your core narrative — they tell a complete story:

1. Public interest in Apple AI rises → **(Obj 1)**
2. Stock responds — we can measure the premium → **(Obj 2)**
3. Apple was investing all along (R&D) → **(Obj 4)**
4. AI searches are a better predictor than hardware searches → **(Obj 6)**

Mention Objectives 3, 5, 7, and 8 briefly as supporting evidence or in the Key Insights slide.

---

## Model for Slide 11

**Linear Regression** — predicting AAPL monthly returns from Google Trends data.

- **Input (X):** "Apple AI" search index, "Apple Intelligence" search index
- **Output (Y):** AAPL monthly % return
- **Metric:** R², MAE
- **Why this model:** Simple, interpretable, directly answers whether search interest predicts returns

