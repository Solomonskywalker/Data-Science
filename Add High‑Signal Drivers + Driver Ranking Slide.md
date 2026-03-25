# Plan: Add High‑Signal Drivers + Driver Ranking Slide

**Summary**  
Add the strongest stock drivers (earnings surprise, guidance proxy, margins/Services growth), integrate into the weekly model, and produce a driver‑ranking slide that clearly shows which variables have the strongest signal versus AI.

## Implementation Changes
- **Earnings surprise (already present)**
  - Keep `eps_surprise`, `eps_surprise_pct`, and `earnings_week_flag` in weekly features.
- **Guidance proxy (news sentiment around earnings)**
  - Create `earnings_week_sentiment` by extracting GDELT sentiment for the same week as each earnings event.
  - Add `guidance_proxy = earnings_week_sentiment` to weekly features.
- **Margins + Services growth**
  - Pull Apple gross margin and Services revenue from Macrotrends/10‑Q/10‑K.
  - Compute quarterly gross margin % and Services revenue growth.
  - Forward‑fill quarterly values to weekly and merge into `master_weekly_features.csv`.

## Analysis Updates
- Recompute correlations and model comparisons including:
  - `eps_surprise`, `guidance_proxy`, `gross_margin_pct`, `services_revenue_growth`.
- Generate a **driver ranking table** sorted by absolute correlation with weekly returns.

## Visuals + Slides
- Add a new chart: **Driver Ranking Bar Chart** (top 5–8 signals).
- Update key‑insight slide to explicitly show:
  - Strongest drivers (SPY/XLK, earnings surprise, margins).
  - AI signals as weak baseline.

## Checklist + Logs
- Refresh checklist v2.
- Append run entry to `progress_log.csv`.

## Test Plan
- Earnings week sentiment aligns to earnings week.
- Gross margin and services growth populated for multiple quarters.
- Driver ranking chart renders and is readable.
- Model comparison runs without NaNs for the new signals.

## Assumptions
- Guidance proxy uses **earnings‑week sentiment** (GDELT).
- Gross margin + Services growth can be extracted from Macrotrends or 10‑Q/10‑K.
- AI metrics remain for comparison but not expected to be top drivers.
