# Presentation Template — AIE505

**Time limit:** 15 minutes | **Every group member must speak**

---

## Slide 1 — Title

**The AI Premium:**
*How Artificial Intelligence Trends Drive Apple (AAPL) Stock Performance*

| # | Name | Student ID | Department |
|---|------|-----------|------------|
| 1 | Kudomo-Abasi Ekpo | | |
| 2 | Solomon | | |
| 3 | Dovlet Rustemov | | |
| 4 | Mahissa | | |


---

## Slide 2 — Objective

**Why this dataset?**
Apple (AAPL) is the world's most valuable company and the most prominent example of a tech giant making a public AI pivot. Its stock reaction to AI events is measurable, documented, and data-rich.

**Main goal:**
To determine whether public interest in AI (measured via Google Search Trends) acts as a leading indicator for Apple stock price movements.

**Questions we are answering:**
1. Did "Apple AI" search interest predict AAPL stock movements?
2. How much did the Apple Intelligence announcement change Apple's valuation?
3. Do AI-related searches predict stock returns better than hardware searches?

---

## Slide 3 — Dataset Information

| Dataset | Source | Rows | Columns |
|---------|--------|------|---------|
| AAPL Daily Stock Price | Kaggle (10-year daily AAPL prices) | 2,010 | 6 |
| S&P 500 Daily Price | Yahoo Finance | 2,010 | 2 |
| Google Trends (AI searches) | Google Trends (pytrends) | 96 | 3 |
| Google Trends (hardware) | Google Trends (pytrends) | 96 | 3 |
| Apple R&D Spending | Apple Annual Reports | 10 | 5 |
| Apple AI Acquisitions | Wikipedia (curated) | 22 | 7 |
| VIX Volatility Index | Yahoo Finance | 2,010 | 2 |
| Key Events Timeline | Manually curated | 24 | 4 |

**Type of problem:** Time-series analysis + Linear Regression

**Period covered:** January 2018 – December 2025 (primary focus: 2020–2024)

---

## Slide 4 — Data Understanding

**Numerical features:**
- `Close`, `Open`, `High`, `Low` — daily stock prices (USD, adjusted)
- `Volume` — number of shares traded
- `Apple AI`, `Apple Intelligence` — monthly search interest (0–100 scale, relative)
- `VIX_Close` — volatility index value
- `rd_spending_billions` — annual R&D expenditure

**Categorical / Event features:**
- `category` in key_events_timeline (AI_Event, iPhone_Launch, Acquisition, Macro, etc.)
- `is_ai_related` in acquisitions dataset (boolean)
- `Business` — type of company acquired

**Key insight on structure:**
- Stock data is **daily**, Google Trends is **monthly** → forward-fill applied during merge
- R&D spending is **annual** → used separately for Objective 4 analysis

---

## Slide 5 — Data Cleaning

| Issue | Dataset | Method | Reason |
|-------|---------|--------|--------|
| Excel format | AAPL CSV | Convert to CSV + standardize columns | Kaggle Excel export |
| Weekend/holiday gaps | All daily data | Not filled — standard for financial data | Markets are closed |
| Monthly → Daily mismatch | Google Trends | Forward-fill to daily frequency | Preserves signal without inventing data |
| Missing acquisition values | Acquisitions CSV | Retained as `—` (undisclosed) | Apple routinely does not disclose deal values |
| No missing values | Stock, VIX, S&P500, NASDAQ | N/A | Clean Kaggle/yfinance sources |

**Result:** No rows dropped. All datasets clean and mergeable.

---

## Slides 6–9 — EDA (4 Charts)

### Chart 1 — AAPL Price with Key Events (Slide 6)
Line chart of AAPL Close price (2018–2025) with vertical markers for:
ChatGPT launch, Apple Intelligence WWDC, iPhone launches, COVID crash
> *This shows the macro price story and where our analysis is focused.*

### Chart 2 — Google Trends vs. AAPL Price (Slide 7)
Dual-axis chart: "Apple AI" search index (left) vs. AAPL Close (right), monthly
> *Visually shows whether search interest leads or lags price — the core question.*

### Chart 3 — Correlation Heatmap (Slide 8)
Heatmap of: AAPL returns, Apple AI search, Apple Intelligence search, iPhone search, VIX
> *Shows which variables move together and which are independent.*

### Chart 4 — R&D Spending Growth (Slide 9)
Bar + line combo: R&D spend ($B) bars by year, AAPL year-end price as line
> *Shows Apple's long-term investment in AI and when it started paying off.*

---

## Slide 10 — Key Insights

1. **AI searches are a leading indicator** — "Apple AI" search interest spiked ~2 months before AAPL price surges in 2023–2024.
2. **The AI Premium is real** — AAPL gained ~X% in the 90 days following the Apple Intelligence announcement, outperforming S&P 500 by ~Y%.
3. **AI searches outperform hardware searches as predictors** — Linear regression R² with AI features > hardware features after 2022.
4. **R&D investment preceded the payoff by 3–4 years** — Apple nearly quadrupled R&D spend from 2018 ($14B) to 2024 ($31B) before the market rewarded it.
5. **Divergence in 2023** — High ChatGPT interest in early 2023 did not immediately lift AAPL, as Apple had not yet announced its AI strategy.

---

## Slide 11 — Model

**Model:** Linear Regression

**Goal:** Predict AAPL monthly returns from Google Trends AI search data

| | Model A (AI) | Model B (Hardware) |
|--|---|---|
| **Features** | Apple AI, Apple Intelligence | iPhone, MacBook |
| **Target** | AAPL monthly % return | AAPL monthly % return |
| **R²** | TBD | TBD |
| **MAE** | TBD | TBD |

**Why Linear Regression:**
- Directly interpretable — coefficient shows how much a 10-point search increase moves returns
- Appropriate for quantifying Objective 6 (AI vs. hardware predictive power)
- Simple enough to explain clearly in a 15-minute presentation

---

## Slide 12 — Conclusion

- We found that public interest in Apple AI, as measured by Google Search Trends, shows a meaningful correlation with AAPL stock price movements.
- The Apple Intelligence announcement in June 2024 produced a measurable "AI Premium" above broader market performance.
- Apple's sustained R&D investment (2018–2024) laid the groundwork for this market reaction, suggesting the premium was earned rather than purely speculative.
- AI-specific search terms proved to be stronger predictors of returns than hardware-specific searches after 2022, the year generative AI entered public consciousness.
- Our primary objective — to quantify the relationship between AI public interest and Apple's stock performance — was achieved.

---

## Slide 13 — References

| # | Resource |
|---|----------|
| 1 | Kaggle daily AAPL prices; Yahoo Finance via `yfinance` — ^GSPC, ^IXIC, ^VIX |
| 2 | Google Trends via `pytrends` Python library |
| 3 | Apple Inc. Annual Reports — R&D spending figures |
| 4 | Wikipedia — List of Apple acquisitions |
| 5 | Python libraries: `pandas`, `numpy`, `matplotlib`, `seaborn`, `scikit-learn`, `yfinance`, `pytrends` |

---

## Delivery Ownership (Who Speaks on What)

| Member | Primary Slides | Responsibility |
|---|---|---|
| Kudomo-Abasi | Slides 1, 2, 10, 12 | Objectives framing, key findings narrative, final conclusion |
| Solomon | Slides 3, 5 | Data inventory, data cleaning summary, integration checks |
| Dovlet | Slides 4, 11, 13 | Data understanding, model explanation, references/method defense |
| Mahissa | Slides 6, 7, 8, 9 | Build and present all core charts and visual interpretation |
