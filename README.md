# AIE505 — The AI Premium: How Artificial Intelligence Trends Drive Apple (AAPL) Stock Performance

**Course:** AIE505 — Data Science and Artificial Intelligence
**Instructor:** Prof. Dr. Gülsüm AŞIKSOY
**Group Members:**
- Kudomo-Abasi Ekapenyong
- Solomon (Skywalker)
- Dovlet Rustemov

---

## Project Overview

This project investigates whether public interest in Artificial Intelligence — measured through Google Search Trends — acts as a leading indicator for Apple's (AAPL) stock performance. We analyse the period **2018–2025**, with primary focus on **2020–2024**, to capture:

| Period | Story |
|--------|-------|
| 2018–2019 | Pre-AI baseline |
| 2020–2022 | COVID recovery + pre-generative AI |
| Nov 2022 | ChatGPT launches — forces industry response |
| 2023 | Apple's AI investment phase |
| Jun 2024 | Apple Intelligence announced at WWDC |
| Sep 2024 | iPhone 16 ships with Apple Intelligence |

---

## Research Objectives

See [`docs/objectives.md`](docs/objectives.md) for the full breakdown of all 8 objectives mapped to datasets and planned analysis.

---

## Repository Structure

```
data-science/
├── README.md                    ← you are here
├── fetch_additional_data.py     ← script that pulled S&P 500, NASDAQ, VIX, events
├── notebooks/                   ← Jupyter notebooks (EDA, modelling)
│   └── 01_eda.ipynb
├── datasets/                    ← all CSV data files
│   ├── aapl_yfinance_2018_2025.csv
│   ├── sp500_2018_2025.csv
│   ├── nasdaq_2018_2025.csv
│   ├── vix_2018_2025.csv
│   ├── trends_apple_ai_intelligence.csv
│   ├── trends_siri_ai.csv
│   ├── trends_hardware_baseline.csv
│   ├── apple_acquisitions_ai.csv
│   ├── apple_rd_spending.csv
│   ├── key_events_timeline.csv
│   └── archive/                 ← old Kaggle CSVs (not used in analysis)
└── docs/
    ├── guidelines.md            ← professor's assignment brief
    ├── presentation_template.md ← slide-by-slide structure
    ├── objectives.md            ← 8 objectives mapped to data + methods
    └── datasets.md              ← dataset reference sheet
```

---

## Quick Start

```bash
# 1. Activate the virtual environment
source venv/bin/activate

# 2. Launch Jupyter
jupyter notebook notebooks/01_eda.ipynb
```

---

## Key Dates

| Date | Event |
|------|-------|
| Nov 2022 | ChatGPT launches |
| Jun 2024 | Apple Intelligence announced (WWDC) |
| Sep 2024 | iPhone 16 + Apple Intelligence ships |
| 2026 | Presentation deadline |
