# Project Instructions — The AI Premium

**Course:** AIE505 — Data Science and Artificial Intelligence
**Team:** Kudomo-Abasi Ekapenyong · Solomon (Skywalker) · Dovlet Rustemov
**Log:** [`progress_log.csv`](progress_log.csv)

---

## How to Work on This Project

1. Before starting any task, check `progress_log.csv` for what's done and what's pending.
2. When you complete a task, add a row to `progress_log.csv` with the date, your name, what you did, and the status.
3. All notebooks go in `notebooks/`. Name them `0X_descriptive_name.ipynb`.
4. All data files go in `datasets/`. Document any new file in `docs/datasets.md`.
5. Run everything inside the virtual environment: `source venv/bin/activate`

---

## Project Phases

### Phase 1 — Data Collection ✅
*Goal: Assemble all datasets needed for the 8 objectives.*

| Task | File(s) | Status |
|------|---------|--------|
| AAPL daily stock price (2018–2025) | `aapl_yfinance_2018_2025.csv` | Done |
| S&P 500 daily price (2018–2025) | `sp500_2018_2025.csv` | Done |
| NASDAQ daily price (2018–2025) | `nasdaq_2018_2025.csv` | Done |
| VIX volatility index (2018–2025) | `vix_2018_2025.csv` | Done |
| Google Trends — Apple AI / Apple Intelligence | `trends_apple_ai_intelligence.csv` | Done |
| Google Trends — Siri AI / ChatGPT | `trends_siri_ai.csv` | Done |
| Google Trends — iPhone / MacBook baseline | `trends_hardware_baseline.csv` | Done |
| Google Trends — Apple Intelligence (2015–2024, weekly) | `trends_apple_intelligence_2015_2024.csv` | Done |
| Apple AI acquisitions | `apple_acquisitions_ai.csv` | Done |
| Apple R&D spending (annual) | `apple_rd_spending.csv` | Done |
| Key events timeline | `key_events_timeline.csv` | Done |

---

### Phase 2 — Exploratory Data Analysis (EDA)
*Goal: Understand the data, spot patterns, identify gaps before modelling.*

**Notebook:** `notebooks/01_eda.ipynb`

| Task | Objective(s) | Owner | Status |
|------|-------------|-------|--------|
| Load and clean all datasets | All | — | Pending |
| Plot AAPL price + volume over time | 2, 7 | — | Pending |
| Plot Google Trends (AI vs hardware) over time | 1, 6 | — | Pending |
| Overlay search trends on AAPL price (dual axis) | 1 | — | Pending |
| Mark key events on price chart | 2, 5 | — | Pending |
| Plot R&D spending vs year-end stock price | 4 | — | Pending |
| Plot AI acquisitions on price timeline | 5 | — | Pending |
| Compute basic stats (mean, std, correlation matrix) | All | — | Pending |

---

### Phase 3 — Analysis & Modelling
*Goal: Answer each of the 8 research objectives with a method and a result.*

**Notebook:** `notebooks/02_analysis.ipynb`

| Task | Objective | Method | Owner | Status |
|------|-----------|--------|-------|--------|
| Cross-correlation: search trends vs. AAPL (lags 0–12 months) | 1, 3 | `numpy.correlate` / pandas | — | Pending |
| Event study: AAPL returns 30/60/90 days around WWDC Jun 2024 | 2 | Mean return comparison | — | Pending |
| Lag bar chart — peak correlation month | 3 | Cross-correlation | — | Pending |
| Annual R&D spend vs year-end price correlation | 4 | Pearson correlation | — | Pending |
| Event study: 30-day window around each AI acquisition | 5 | CAR (cumulative abnormal return) | — | Pending |
| Linear regression — Model A: AI searches → AAPL returns | 6 | `sklearn` LinearRegression | — | Pending |
| Linear regression — Model B: hardware searches → AAPL returns | 6 | `sklearn` LinearRegression | — | Pending |
| Compare R² between Model A and Model B | 6 | R², MAE | — | Pending |
| Rolling 30-day volatility vs. search interest | 7 | Rolling std + correlation | — | Pending |
| Identify divergence periods (high search, flat/negative return) | 8 | Threshold filter | — | Pending |

---

### Phase 4 — Visualisations for Presentation
*Goal: Produce publication-ready charts for each slide.*

**Notebook:** `notebooks/03_visuals.ipynb`

| Chart | Slide | Status |
|-------|-------|--------|
| Dual-axis: search interest vs. AAPL price | Obj 1 | Pending |
| Annotated price chart — WWDC event marker | Obj 2 | Pending |
| Lag correlation bar chart | Obj 3 | Pending |
| R&D spend bar + stock price line combo | Obj 4 | Pending |
| Acquisitions timeline on price chart | Obj 5 | Pending |
| Scatter plots + regression lines (AI vs hardware) | Obj 6 | Pending |
| Volatility chart with VIX + search overlay | Obj 7 | Pending |
| Divergence chart — gap zones | Obj 8 | Pending |

---

### Phase 5 — Presentation
*Goal: 15-minute slide deck. See [`docs/presentation_template.md`](docs/presentation_template.md).*

**Core narrative (prioritise these 4 objectives):**
1. Public interest in Apple AI rises → **Obj 1**
2. Stock responds — we can measure the premium → **Obj 2**
3. Apple was investing all along (R&D) → **Obj 4**
4. AI searches predict returns better than hardware searches → **Obj 6**

Mention Obj 3, 5, 7, 8 briefly as supporting evidence.

---

## Reference Docs

| File | Purpose |
|------|---------|
| `docs/objectives.md` | Full breakdown of all 8 objectives, methods, and expected findings |
| `docs/datasets.md` | Every dataset: source, columns, row count, role |
| `docs/guidelines.md` | Professor's assignment brief |
| `docs/presentation_template.md` | Slide-by-slide structure |

---

## Key Dates

| Date | Event |
|------|-------|
| Nov 2022 | ChatGPT launches — market inflection point |
| Jun 10, 2024 | Apple Intelligence announced at WWDC |
| Sep 9, 2024 | iPhone 16 + Apple Intelligence ships |
| 2026 | Presentation deadline |
