#!/usr/bin/env python3
from pathlib import Path
import re
import pandas as pd
import requests
import json
from google.cloud import bigquery
from io import StringIO
import numpy as np
import yfinance as yf

DATASETS = Path('datasets')
DATASETS.mkdir(exist_ok=True)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}
SEC_HEADERS = {
    'User-Agent': 'Kudomo-Research/1.0 (data-science project; contact=research@example.com)'
}


def _extract_chart_data(html: str) -> list[dict]:
    key = 'var chartData = '
    start = html.find(key)
    if start == -1:
        raise RuntimeError('chartData not found in Macrotrends response')
    i = start + len(key)
    in_str = False
    escape = False
    depth = 0
    end = None
    for j in range(i, len(html)):
        ch = html[j]
        if in_str:
            if escape:
                escape = False
            elif ch == '\\\\':
                escape = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    end = j + 1
                    break
    if end is None:
        raise RuntimeError('Failed to parse chartData array')
    data_str = html[i:end]
    return json.loads(data_str)


def _fetch_macrotrends_series(series_type: str) -> pd.DataFrame:
    url = (
        'https://www.macrotrends.net/production/stocks/desktop/'
        f'fundamental_iframe.php?t=AAPL&type={series_type}'
        '&statement=income-statement&freq=Q&sub='
    )
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    data = _extract_chart_data(resp.text)
    df = pd.DataFrame(data)
    if df.empty or 'date' not in df.columns:
        raise RuntimeError(f'No chart data available for {series_type}')
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    for c in df.columns:
        if c != 'date':
            df[c] = (
                df[c]
                .astype(str)
                .replace('NULL', pd.NA)
                .str.replace(r'[^0-9\\.-]', '', regex=True)
            )
            df[c] = pd.to_numeric(df[c], errors='coerce')
    df = df.dropna(subset=['date']).sort_values('date')
    return df


def fetch_macrotrends_fundamentals() -> Path:
    # Total revenue (quarterly)
    try:
        rev = _fetch_macrotrends_series('revenue')
    except Exception as exc:
        raise RuntimeError(f'Failed to fetch Macrotrends revenue: {exc}')

    df = rev[['date', 'v1', 'v2', 'v3']].rename(
        columns={
            'v1': 'total_revenue_ttm',
            'v2': 'total_revenue_quarterly',
            'v3': 'total_revenue_yoy_growth',
        }
    )

    # Gross profit (quarterly) to compute gross margin
    try:
        gp = _fetch_macrotrends_series('gross-profit')
        gp = gp[['date', 'v2']].rename(columns={'v2': 'gross_profit_quarterly'})
        df = df.merge(gp, on='date', how='left')
    except Exception:
        pass

    # Optional series (if exposed by Macrotrends)
    optional_series = {
        'services-revenue': 'services_revenue_quarterly',
        'iphone-revenue': 'iphone_revenue_quarterly',
    }
    for series_type, col_name in optional_series.items():
        try:
            series_df = _fetch_macrotrends_series(series_type)
        except Exception:
            continue
        if 'v2' in series_df.columns:
            series_df = series_df[['date', 'v2']].rename(columns={'v2': col_name})
            df = df.merge(series_df, on='date', how='left')

    out = DATASETS / 'apple_fundamentals_quarterly.csv'
    df.to_csv(out, index=False)
    return out


def _parse_segment_table(df: pd.DataFrame) -> pd.DataFrame:
    raw = df.copy()
    if raw.empty:
        return pd.DataFrame()

    # Normalize headers
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = [' '.join([str(c) for c in col if str(c) != 'nan']).strip() for col in raw.columns]
    raw.columns = [str(c).strip() for c in raw.columns]

    # Require at least 3 rows for header parsing
    if len(raw) < 4:
        return pd.DataFrame()

    # Header rows are often in the first 2-3 rows; detect dates across them
    candidate_rows = raw.iloc[:3].copy()

    def parse_date_cell(val):
        if pd.isna(val):
            return pd.NaT
        text = str(val)
        # Extract Month Day, Year patterns
        m = re.search(
            r"(January|February|March|April|May|June|July|August|September|October|November|December)\\s+\\d{1,2},\\s+\\d{4}",
            text,
        )
        if m:
            return pd.to_datetime(m.group(0), errors="coerce")
        return pd.to_datetime(text, errors="coerce")

    # Use only "Three Months Ended" columns
    use_cols = []
    for col_idx in range(raw.shape[1]):
        col_texts = [str(candidate_rows.iloc[r, col_idx]) for r in range(len(candidate_rows))]
        if any("three months ended" in t.lower() for t in col_texts):
            use_cols.append(True)
        else:
            use_cols.append(False)

    dates = []
    current_date = None
    for col_idx in range(raw.shape[1]):
        if not use_cols[col_idx]:
            dates.append(None)
            continue
        dt = pd.NaT
        for r in range(len(candidate_rows)):
            val = candidate_rows.iloc[r, col_idx]
            parsed = parse_date_cell(val)
            if pd.notna(parsed):
                dt = parsed
                break
        if pd.notna(dt):
            current_date = dt
        dates.append(current_date)

    # Identify label per row using first three columns
    def row_label(row):
        for idx in range(min(3, len(row))):
            val = str(row.iloc[idx])
            if val and val.lower() != 'nan':
                return val.strip()
        return ''

    labeled = raw.copy()
    labeled['__label__'] = labeled.apply(row_label, axis=1)
    iphone_row = labeled[labeled['__label__'].str.contains('iPhone', case=False, na=False)]
    services_row = labeled[labeled['__label__'].str.contains('Services', case=False, na=False)]
    if iphone_row.empty or services_row.empty:
        return pd.DataFrame()

    def extract_value(row, cols):
        values = []
        for j in cols:
            if j >= len(row):
                continue
            v = row.iloc[j]
            if isinstance(v, str) and v.strip() == '-':
                continue
            v = pd.to_numeric(str(v).replace(',', '').replace('$', ''), errors='coerce')
            if pd.notna(v):
                values.append(v)
        if not values:
            return np.nan
        return max(values)

    records = []
    unique_dates = sorted({d for d in dates if d is not None})
    for dt in unique_dates:
        cols = [i for i, d in enumerate(dates) if d == dt]
        iphone_val = extract_value(iphone_row.iloc[0], cols)
        services_val = extract_value(services_row.iloc[0], cols)
        records.append(
            {
                'date': dt,
                'iphone_revenue_quarterly': iphone_val,
                'services_revenue_quarterly': services_val,
            }
        )
    return pd.DataFrame(records)


def fetch_apple_segment_revenue() -> pd.DataFrame:
    submissions_url = 'https://data.sec.gov/submissions/CIK0000320193.json'
    resp = requests.get(submissions_url, headers=SEC_HEADERS, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    filings = data.get('filings', {}).get('recent', {})
    forms = filings.get('form', [])
    accession = filings.get('accessionNumber', [])
    primary = filings.get('primaryDocument', [])
    report_dates = filings.get('reportDate', [])

    quarterly_rows = []
    annual_rows = []
    for form, acc, doc, report_date in zip(forms, accession, primary, report_dates):
        if form not in {'10-Q', '10-K'}:
            continue
        report_dt = pd.to_datetime(report_date, errors='coerce')
        if pd.isna(report_dt) or report_dt < pd.Timestamp('2018-01-01') or report_dt > pd.Timestamp('2025-12-31'):
            continue
        acc_nodash = acc.replace('-', '')
        filing_url = f'https://www.sec.gov/Archives/edgar/data/320193/{acc_nodash}/{doc}'
        try:
            filing_html = requests.get(filing_url, headers=SEC_HEADERS, timeout=30).text
        except Exception:
            continue
        try:
            tables = pd.read_html(StringIO(filing_html))
        except Exception:
            continue
        for t in tables:
            seg = _parse_segment_table(t)
            if seg.empty:
                continue
            if form == '10-Q':
                quarterly_rows.append(seg)
            else:
                # 10-K annual: store for Q4 derivation
                annual_rows.append(seg)

    if quarterly_rows:
        quarterly_df = pd.concat(quarterly_rows, ignore_index=True)
        quarterly_df = quarterly_df.drop_duplicates(subset=['date']).sort_values('date')
    else:
        quarterly_df = pd.DataFrame(columns=['date', 'iphone_revenue_quarterly', 'services_revenue_quarterly'])

    annual_df = pd.DataFrame()
    if annual_rows:
        annual_df = pd.concat(annual_rows, ignore_index=True)
        annual_df = annual_df.drop_duplicates(subset=['date']).sort_values('date')

    # Compute Q4 from annual if possible
    if not annual_df.empty:
        quarterly_df = quarterly_df.copy()
        for _, row in annual_df.iterrows():
            fy_end = row['date']
            window_start = fy_end - pd.Timedelta(days=365)
            prior = quarterly_df[(quarterly_df['date'] > window_start) & (quarterly_df['date'] < fy_end)]
            if prior.empty or len(prior) < 3:
                continue
            # Require three distinct quarters in the prior fiscal year
            if prior['date'].nunique() < 3:
                continue
            iphone_q4 = row['iphone_revenue_quarterly'] - prior['iphone_revenue_quarterly'].sum()
            services_q4 = row['services_revenue_quarterly'] - prior['services_revenue_quarterly'].sum()
            quarterly_df = pd.concat(
                [
                    quarterly_df,
                    pd.DataFrame(
                        [
                            {
                                'date': fy_end,
                                'iphone_revenue_quarterly': iphone_q4,
                                'services_revenue_quarterly': services_q4,
                            }
                        ]
                    ),
                ],
                ignore_index=True,
            )
        quarterly_df = quarterly_df.drop_duplicates(subset=['date']).sort_values('date')

    return quarterly_df


def fetch_gdelt_sentiment() -> Path:
    client = bigquery.Client()
    query = """
    WITH filtered AS (
      SELECT
        PARSE_DATE('%Y%m%d', CAST(SQLDATE AS STRING)) AS date,
        AvgTone AS avg_tone
      FROM `gdelt-bq.gdeltv2.events`
      WHERE SQLDATE BETWEEN 20180101 AND 20251231
        AND (
          (REGEXP_CONTAINS(Actor1Name, r'(?i)APPLE') AND REGEXP_CONTAINS(Actor2Name, r'(?i)AI|ARTIFICIAL'))
          OR (REGEXP_CONTAINS(Actor2Name, r'(?i)APPLE') AND REGEXP_CONTAINS(Actor1Name, r'(?i)AI|ARTIFICIAL'))
        )
    )
    SELECT
      DATE_TRUNC(date, MONTH) AS month,
      AVG(avg_tone) AS avg_tone,
      COUNT(*) AS event_count
    FROM filtered
    GROUP BY month
    ORDER BY month
    """
    df = client.query(query).to_dataframe()
    df.rename(columns={'month': 'date'}, inplace=True)
    # Align to month-end for merge consistency
    df['date'] = pd.to_datetime(df['date']).dt.to_period('M').dt.to_timestamp('M')
    # Zero-fill missing months
    if not df.empty:
        full_index = pd.date_range(df['date'].min(), df['date'].max(), freq='M')
        df = df.set_index('date').reindex(full_index).fillna(0.0).reset_index()
        df.rename(columns={'index': 'date'}, inplace=True)
    out = DATASETS / 'apple_ai_news_sentiment_monthly.csv'
    df.to_csv(out, index=False)
    return out


def fetch_gdelt_sentiment_weekly() -> Path:
    client = bigquery.Client()
    query = """
    WITH filtered AS (
      SELECT
        PARSE_DATE('%Y%m%d', CAST(SQLDATE AS STRING)) AS date,
        AvgTone AS avg_tone
      FROM `gdelt-bq.gdeltv2.events`
      WHERE SQLDATE BETWEEN 20180101 AND 20251231
        AND (
          (REGEXP_CONTAINS(Actor1Name, r'(?i)APPLE') AND REGEXP_CONTAINS(Actor2Name, r'(?i)AI|ARTIFICIAL'))
          OR (REGEXP_CONTAINS(Actor2Name, r'(?i)APPLE') AND REGEXP_CONTAINS(Actor1Name, r'(?i)AI|ARTIFICIAL'))
        )
    )
    SELECT
      DATE_TRUNC(date, WEEK(MONDAY)) AS week_start,
      AVG(avg_tone) AS avg_tone,
      COUNT(*) AS event_count
    FROM filtered
    GROUP BY week_start
    ORDER BY week_start
    """
    df = client.query(query).to_dataframe()
    df.rename(columns={'week_start': 'date'}, inplace=True)
    df['date'] = pd.to_datetime(df['date']).dt.to_period('W').dt.to_timestamp('W-FRI')
    # Fill missing weeks
    if not df.empty:
        full_index = pd.date_range(df['date'].min(), df['date'].max(), freq='W-FRI')
        df = df.set_index('date').reindex(full_index).fillna(0.0).reset_index()
        df.rename(columns={'index': 'date'}, inplace=True)
    out = DATASETS / 'apple_ai_news_sentiment_weekly.csv'
    df.to_csv(out, index=False)
    return out


def fetch_earnings_surprise() -> Path:
    ticker = yf.Ticker("AAPL")
    try:
        earnings = ticker.get_earnings_dates(limit=200)
    except Exception:
        earnings = getattr(ticker, "earnings_dates", pd.DataFrame())

    if earnings is None or earnings.empty:
        raise RuntimeError("No earnings data returned from yfinance")

    earnings = earnings.reset_index()
    # Normalize columns
    col_map = {
        "Earnings Date": "earnings_date",
        "Earnings Date(s)": "earnings_date",
        "Reported EPS": "eps_actual",
        "EPS Estimate": "eps_estimate",
    }
    earnings.columns = [col_map.get(c, c) for c in earnings.columns]
    if "earnings_date" not in earnings.columns:
        earnings.rename(columns={"index": "earnings_date"}, inplace=True)
    earnings["earnings_date"] = pd.to_datetime(earnings["earnings_date"], errors="coerce").dt.date
    earnings["earnings_date"] = pd.to_datetime(earnings["earnings_date"])
    for c in ["eps_actual", "eps_estimate"]:
        if c in earnings.columns:
            earnings[c] = pd.to_numeric(earnings[c], errors="coerce")

    earnings["eps_surprise"] = earnings["eps_actual"] - earnings["eps_estimate"]
    earnings["eps_surprise_pct"] = earnings["eps_surprise"] / earnings["eps_estimate"]

    out = DATASETS / "aapl_earnings_surprise.csv"
    earnings[["earnings_date", "eps_actual", "eps_estimate", "eps_surprise", "eps_surprise_pct"]].to_csv(out, index=False)
    return out


def fetch_employee_count() -> Path:
    url = "https://www.macrotrends.net/stocks/charts/AAPL/apple/number-of-employees"
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    tables = pd.read_html(StringIO(resp.text))
    if not tables:
        raise RuntimeError("No employee count table found")
    df = tables[0]
    df.columns = ["date", "employees"]
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["employees"] = pd.to_numeric(df["employees"].astype(str).str.replace(",", ""), errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date")
    out = DATASETS / "apple_employee_count.csv"
    df.to_csv(out, index=False)
    return out


def main() -> None:
    fund_path = fetch_macrotrends_fundamentals()
    # Merge Apple segment revenue from SEC filings
    segment_df = fetch_apple_segment_revenue()
    if not segment_df.empty:
        base_df = pd.read_csv(fund_path)
        base_df['date'] = pd.to_datetime(base_df['date'], errors='coerce')
        segment_df['date'] = pd.to_datetime(segment_df['date'], errors='coerce')
        # Align segment dates to quarter end to match Macrotrends dates
        segment_df['date'] = segment_df['date'].dt.to_period('Q').dt.to_timestamp('Q')
        merged = base_df.merge(segment_df, on='date', how='left')
        merged.to_csv(fund_path, index=False)
    sent_path = fetch_gdelt_sentiment()
    sent_weekly_path = fetch_gdelt_sentiment_weekly()
    earnings_path = fetch_earnings_surprise()
    emp_path = fetch_employee_count()
    print(f'Saved fundamentals: {fund_path}')
    print(f'Saved sentiment: {sent_path}')
    print(f'Saved sentiment weekly: {sent_weekly_path}')
    print(f'Saved earnings: {earnings_path}')
    print(f'Saved employees: {emp_path}')


if __name__ == '__main__':
    main()
