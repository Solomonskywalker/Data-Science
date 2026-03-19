import pandas as pd
from pathlib import Path

# 1. Load DataFrames
df_stock = pd.read_csv("archive/appl_1980_2026/AAPL_1980_2026_Master.csv")
df_trends = pd.read_csv("trends_apple_multifaceted.csv")

# 2. Date Alignment
df_stock['date'] = pd.to_datetime(df_stock['date'])
df_trends['date'] = pd.to_datetime(df_trends['date'])

# 3. Merge (Matching weekly trends to daily stock)
# We use 'fill' to fill the search interest for the days between weekly updates
df_combined = pd.merge_asof(df_stock.sort_values('date'),
                            df_trends.sort_values('date'),
                            on='date', direction='backward')

# 4. THE RESEARCH QUESTIONS (Math)
# Q1: Does AI search correlate with Price?
ai_corr = df_combined['Apple Intelligence'].corr(df_combined['close'])

# Q2: Does iPhone search correlate better?
iphone_corr = df_combined['iPhone'].corr(df_combined['close'])

# 5. Output Results
print("--- RESEARCH PROJECT: CORRELATION RESULTS ---")
print(f"AI Search vs. Stock Price: {ai_corr:.2f}")
print(f"iPhone Search vs. Stock Price: {iphone_corr:.2f}")

if ai_corr > iphone_corr:
    print("\n✅ INSIGHT: AI is currently a stronger driver of valuation than hardware searches.")
else:
    print("\n✅ INSIGHT: Traditional hardware interest still dominates stock movement.")