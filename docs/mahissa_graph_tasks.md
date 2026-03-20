# Mahissa Graph Tasks

## Goal

Generate all visual assets needed for the presentation using Python and Codex, aligned to the objectives in `docs/objectives.md`.

## Priority A (Must Have for 15-Min Presentation)

### 1) AAPL Price with Key Events (Slide 6)

- Objective link: Objective 2
- Inputs: `aapl_yfinance_2018_2025.csv`, `key_events_timeline.csv`
- Chart type: line chart + vertical event markers
- Output file: `datasets/archive/appl_1980_2026/chart_aapl_key_events.png`
- Caption: highlight price regime changes around major AI/macroeconomic events.

### 2) Google Trends vs AAPL Price (Slide 7)

- Objective link: Objective 1
- Inputs: `trends_apple_ai_intelligence.csv`, `aapl_yfinance_2018_2025.csv`
- Chart type: dual-axis line chart (trend index vs close price)
- Output file: `datasets/archive/appl_1980_2026/chart_trends_vs_price.png`
- Caption: show whether trend spikes lead or lag price movement.

### 3) Correlation Heatmap (Slide 8)

- Objective link: Objectives 1 and 6
- Inputs: merged features (`AI`, `Apple Intelligence`, `iPhone search`, returns, `VIX`)
- Chart type: annotated correlation heatmap
- Output file: `datasets/archive/appl_1980_2026/chart_correlation_heatmap.png`
- Caption: compare strength and direction of core relationships.

### 4) R&D Spend vs AAPL Year-End Price (Slide 9)

- Objective link: Objective 4
- Inputs: `apple_rd_spending.csv`, yearly AAPL summary from price data
- Chart type: bar + line combo
- Output file: `datasets/archive/appl_1980_2026/chart_rd_vs_price.png`
- Caption: show long-run investment buildup before valuation re-rating.

## Priority B (Support Charts If Time Allows)

### 5) Lag Correlation by Month

- Objective link: Objective 3
- Chart type: bar chart of lag 0-12 month correlation coefficients
- Output file: `datasets/archive/appl_1980_2026/chart_lag_correlation.png`

### 6) Acquisition Event Window Chart

- Objective link: Objective 5
- Chart type: timeline with acquisition markers over AAPL price
- Output file: `datasets/archive/appl_1980_2026/chart_acquisition_impact.png`

### 7) AI Hype vs Volatility

- Objective link: Objective 7
- Chart type: rolling volatility with VIX overlay and search-interest band
- Output file: `datasets/archive/appl_1980_2026/chart_hype_volatility.png`

### 8) Search-Value Divergence Highlight

- Objective link: Objective 8
- Chart type: divergence area or highlighted gap periods
- Output file: `datasets/archive/appl_1980_2026/chart_divergence_zones.png`

## Quality Checklist

- Use consistent colors, font size, and date formatting across all figures.
- Include axis labels, units, legends, and readable title/subtitle.
- Save all images at presentation quality (minimum 1600px width).
- Keep chart code reproducible and deterministic from dataset files.
- Attach one short interpretation line per chart for slide narration.
