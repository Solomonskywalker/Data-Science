# ACTION PLAN — The AI Premium
### AIE505 | Kudomo-Abasi · Solomon · Dovlet
### Written: 2026-03-17

---

```
CURRENT STATE --> EDA --> ANALYSIS --> VISUALS --> PRESENTATION
     [DONE]       [2]       [3]          [4]           [5]
```

---

## WHERE WE STAND

- [x] Phase 1 — Data Collection **COMPLETE**
- [ ] Phase 2 — EDA
- [ ] Phase 3 — Analysis & Modelling
- [ ] Phase 4 — Visualisations
- [ ] Phase 5 — Presentation

All datasets are in `datasets/`. Virtual environment is in `venv/`.
Every session: `source venv/bin/activate` before running any notebook.

---

## PHASE 2 — Exploratory Data Analysis

**Notebook:** `notebooks/01_eda.ipynb`

### Step-by-step

```
1. Load & inspect all CSVs
        |
        v
2. Fix known issues (multi-header on AAPL, forward-fill Trends)
        |
        v
3. Compute basic stats (describe, null check, dtypes)
        |
        v
4. Plot AAPL price + volume (2018-2025) with key event markers
        |
        v
5. Dual-axis: Google Trends (Apple AI) vs AAPL Close
        |
        v
6. Correlation heatmap (returns, AI search, iPhone search, VIX)
        |
        v
7. R&D spend bar chart vs year-end stock price
        |
        v
8. Write EDA summary notes in notebook (Markdown cells)
```

### Known data quirks to handle

| Dataset | Issue | Fix |
|---------|-------|-----|
| `aapl_yfinance_2018_2025.csv` | 3-row multi-level header | `pd.read_csv(..., header=2)` or `skiprows=...` |
| Google Trends | Monthly — stock is daily | `resample` or forward-fill after merge |
| `apple_rd_spending.csv` | Annual — standalone analysis | Do NOT merge into daily frame |
| `apple_acquisitions_ai.csv` | Undisclosed deal values (`—`) | Keep as-is; use dates only |

**EDA done when:** Every dataset has been loaded, cleaned, and plotted at least once.
Nothing should be a surprise going into Phase 3.

---

## PHASE 3 — Analysis & Modelling

**Notebook:** `notebooks/02_analysis.ipynb`

Run objectives in this order — each one builds context for the next.

```
Obj 1  -->  Obj 3  -->  Obj 2  -->  Obj 4
(trends        (lag          (event        (R&D
 signal)       calc)          study)        corr)
    \                                        /
     ---------> Obj 6 (regression) <--------
                      |
              Obj 7 (volatility)
                      |
              Obj 5 (acquisitions)
                      |
              Obj 8 (divergences)
```

### Objective-by-objective checklist

#### Obj 1 — Google Trends as Leading Indicator
- [ ] Merge monthly trends with monthly-resampled AAPL returns
- [ ] Pearson correlation at lag 0
- [ ] Output: correlation value + scatter plot

#### Obj 3 — Optimal Lag
- [ ] `numpy.correlate` or `pandas` `.shift()` loop over lags 0–12
- [ ] Record correlation at each lag
- [ ] Output: lag with peak correlation (expected: 1–3 months)

#### Obj 2 — Quantify the AI Premium (event study)
- [ ] Event date: `2024-06-10` (WWDC Apple Intelligence)
- [ ] Compare AAPL returns vs S&P 500 returns in windows: −30d / +30d / +60d / +90d
- [ ] Calculate excess return = AAPL return − S&P return
- [ ] Output: table of excess returns per window

#### Obj 4 — R&D vs Market Performance
- [ ] Annual data: R&D spend per year vs AAPL year-end price
- [ ] Pearson correlation (n=7, years 2018–2024)
- [ ] Output: correlation value + p-value

#### Obj 6 — AI Searches vs Hardware Searches (main model)
- [ ] Prepare feature set X_ai = [Apple AI, Apple Intelligence] (monthly)
- [ ] Prepare feature set X_hw = [iPhone, MacBook] (monthly)
- [ ] Target y = AAPL monthly % return
- [ ] Train/test split: 2018–2022 train / 2023–2024 test
- [ ] Fit Model A (AI features), fit Model B (hardware features)
- [ ] Record R², MAE, coefficients for both
- [ ] Output: comparison table (fills in Slide 11)

#### Obj 7 — Volatility & Hype
- [ ] Compute rolling 30-day std of AAPL daily returns
- [ ] Correlate with monthly AI search index
- [ ] Include VIX as control variable
- [ ] Output: correlation value

#### Obj 5 — AI Acquisition Impact
- [ ] For each acquisition in `apple_acquisitions_ai.csv`:
  - Extract 30-day price window (−15d to +15d)
  - Compute cumulative abnormal return (vs S&P 500 baseline)
- [ ] Average CAR across all acquisitions
- [ ] Output: summary table + annotated chart

#### Obj 8 — Search-to-Value Divergences
- [ ] Define divergence: AI search index > 60 AND AAPL 30-day return < 0
- [ ] Identify all such months in the dataset
- [ ] Highlight 2023 Q1 specifically (ChatGPT hype, no Apple AI product)
- [ ] Output: list of divergence periods

---

## PHASE 4 — Visualisations for Presentation

**Notebook:** `notebooks/03_visuals.ipynb`

All charts to presentation standard: clean labels, consistent colour palette,
no default matplotlib style. Use `seaborn` or `matplotlib` with custom rcParams.

### Colour palette (suggested)

```
AAPL price line  -->  #555555  (dark grey)
AI search trend  -->  #0071e3  (Apple blue)
Hardware search  -->  #ff9500  (Apple orange)
Event markers    -->  #ff3b30  (Apple red)
Background       -->  #ffffff  (white)
```

### Chart checklist

| # | Chart | Slide | Datasets | Status |
|---|-------|-------|----------|--------|
| 1 | AAPL price line + event markers (ChatGPT, WWDC, iPhone launches) | 6 | AAPL, key_events | [ ] |
| 2 | Dual-axis: Apple AI search vs AAPL Close (monthly) | 7 | AAPL, trends_ai | [ ] |
| 3 | Correlation heatmap (returns, searches, VIX) | 8 | All merged | [ ] |
| 4 | R&D spend bars + year-end price line | 9 | rd_spending, AAPL | [ ] |
| 5 | Lag correlation bar chart (lags 0–12) | Obj 3 support | trends_ai, AAPL | [ ] |
| 6 | Event study bar chart (excess returns −30/+30/+60/+90d) | Obj 2 support | AAPL, SP500 | [ ] |
| 7 | Scatter + regression line: AI searches vs returns (Model A) | 11 | trends_ai, AAPL | [ ] |
| 8 | Scatter + regression line: hardware searches vs returns (Model B) | 11 | trends_hw, AAPL | [ ] |
| 9 | Volatility line + AI search overlay + VIX | Obj 7 support | AAPL, VIX, trends_ai | [ ] |
| 10 | Divergence chart — gap zones highlighted | Obj 8 support | trends_ai, AAPL | [ ] |

**Export all charts as PNG** to `assets/charts/` (create folder).
Name convention: `chart_01_aapl_price_events.png`, `chart_02_dual_axis.png`, etc.

---

## PHASE 5 — Presentation

**Slide deck:** Google Slides or PowerPoint.
**Time limit:** 15 minutes. Every member speaks.

### Slide structure recap

```
Slide 01  Title
Slide 02  Objective + Research questions
Slide 03  Dataset overview (table)
Slide 04  Data understanding (features, types, structure)
Slide 05  Data cleaning (issues + fixes table)
Slide 06  EDA Chart 1 — AAPL price + events
Slide 07  EDA Chart 2 — Dual-axis search vs price
Slide 08  EDA Chart 3 — Correlation heatmap
Slide 09  EDA Chart 4 — R&D spend + stock price
Slide 10  Key Insights (5 bullet findings)
Slide 11  Model — Linear Regression (A vs B, R², MAE)
Slide 12  Conclusion
Slide 13  References
```

### Speaking split (suggested — adjust as needed)

```
+-------------------+---------------------------+----------+
| Member            | Slides                    | Topic    |
+-------------------+---------------------------+----------+
| Kudomo-Abasi      | 1, 2, 3                   | Intro    |
| Solomon           | 4, 5, 6, 7                | Data     |
| Dovlet            | 8, 9, 10, 11, 12, 13      | Analysis |
+-------------------+---------------------------+----------+
```
Adjust once modelling results are in — whoever ran Obj 6 should own Slide 11.

### Slide 10 fill-in (complete after Phase 3)

Replace the `~X%` and `~Y%` placeholders with real numbers:

```
"AAPL gained ~X% in 90 days post-WWDC, outperforming S&P 500 by ~Y%"
"Peak correlation at lag = N months"
"Model A R² = __, Model B R² = __"
```

### Slide 11 fill-in (complete after Phase 3, Obj 6)

```
+----------------------+----------------+--------------------+
|                      | Model A (AI)   | Model B (Hardware) |
+----------------------+----------------+--------------------+
| Features             | Apple AI,      | iPhone, MacBook    |
|                      | Apple Intel.   |                    |
| R²                   |   [TBD]        |   [TBD]            |
| MAE                  |   [TBD]        |   [TBD]            |
+----------------------+----------------+--------------------+
```

---

## EXECUTION ORDER (sequenced)

```
Week 1
------
[01_eda.ipynb]
  - Load + clean all data
  - All 4 EDA charts done
  - Heatmap correlation numbers noted

Week 2
------
[02_analysis.ipynb]
  - Obj 1, 3  (cross-correlation, lag)
  - Obj 2     (event study, fill in X% and Y%)
  - Obj 4     (R&D correlation)
  - Obj 6     (regression, fill in R² and MAE)
  - Obj 7, 5, 8 (supporting analysis)

Week 3
------
[03_visuals.ipynb]
  - All 10 charts exported as PNG
  - Charts reviewed and refined

Week 4
------
[Presentation]
  - Slides built using charts + real numbers
  - Speaker notes written
  - Rehearsal (aim for 13 min, 2 min buffer)
  - Final delivery
```

---

## FILE NAMING CONVENTION

```
notebooks/
  01_eda.ipynb
  02_analysis.ipynb
  03_visuals.ipynb

assets/
  charts/
    chart_01_aapl_price_events.png
    chart_02_dual_axis_search_price.png
    chart_03_correlation_heatmap.png
    chart_04_rd_spend_stock.png
    chart_05_lag_correlation.png
    chart_06_event_study_bars.png
    chart_07_regression_ai.png
    chart_08_regression_hardware.png
    chart_09_volatility_vix.png
    chart_10_divergence_zones.png
```

---

## PROGRESS LOG REMINDER

Every time a task is completed, add a row to `progress_log.csv`:

```
date, member, task, notebook, status
2026-03-17, Kudomo-Abasi, "Loaded and cleaned all datasets", 01_eda, Done
```

---

## BLOCKERS TO WATCH

| Risk | Mitigation |
|------|------------|
| Google Trends data is relative (0–100), not absolute | Normalise or note in Slide 4 — this is standard for Trends |
| Low R² in regression models | Expected — stock returns are noisy. Report honestly; context is in Slide 12 |
| AI acquisitions have no deal value | Use only event dates for study; note undisclosed values in Slide 3 |
| 15-minute time limit is tight | Core story = Obj 1, 2, 4, 6 only. Obj 3, 5, 7, 8 are one sentence each on Slide 10 |
| R&D correlation has only n=7 data points | Report with caveat; directional insight is valid |
