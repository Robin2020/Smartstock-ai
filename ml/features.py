import pandas as pd
import numpy as np
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from api.db import get_connection

def load_sales(product_id: int, days: int = 548) -> pd.DataFrame:
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("""
        SELECT sale_date, quantity_sold, quantity_wasted,
               stock_level_eod, was_on_promotion
        FROM daily_sales
        WHERE product_id = %s
        ORDER BY sale_date ASC
        LIMIT %s
    """, (product_id, days))
    rows = cur.fetchall()
    conn.close()
    return pd.DataFrame(rows)

def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['sale_date'] = pd.to_datetime(df['sale_date'])
    df = df.sort_values('sale_date').reset_index(drop=True)

    # Convert numeric columns from Decimal (PostgreSQL) to float
    numeric_cols = ['quantity_sold', 'quantity_wasted', 'stock_level_eod']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Calendar features
    df['day_of_week']    = df['sale_date'].dt.dayofweek
    df['month']          = df['sale_date'].dt.month
    df['week_of_year']   = df['sale_date'].dt.isocalendar().week.astype(int)
    df['is_weekend']     = (df['day_of_week'] >= 5).astype(int)
    df['is_month_start'] = df['sale_date'].dt.is_month_start.astype(int)
    df['is_month_end']   = df['sale_date'].dt.is_month_end.astype(int)

    # Promotion flag
    df['was_on_promotion'] = df['was_on_promotion'].astype(int)

    # Lag features
    for lag in [1, 2, 3, 7, 14, 21]:
        df[f'lag_{lag}d'] = df['quantity_sold'].shift(lag)

    # Rolling statistics
    df['rolling_mean_7d']  = df['quantity_sold'].shift(1).rolling(7).mean()
    df['rolling_std_7d']   = df['quantity_sold'].shift(1).rolling(7).std()
    df['rolling_mean_14d'] = df['quantity_sold'].shift(1).rolling(14).mean()
    df['rolling_mean_28d'] = df['quantity_sold'].shift(1).rolling(28).mean()
    df['rolling_max_7d']   = df['quantity_sold'].shift(1).rolling(7).max()
    df['rolling_min_7d']   = df['quantity_sold'].shift(1).rolling(7).min()

    # Exponential weighted mean
    df['ewm_7d']  = df['quantity_sold'].shift(1).ewm(span=7).mean()
    df['ewm_14d'] = df['quantity_sold'].shift(1).ewm(span=14).mean()

    # Day-of-week average (expected pattern per weekday)
    dow_avg = df.groupby('day_of_week')['quantity_sold'].mean().rename('dow_avg')
    df = df.join(dow_avg, on='day_of_week', rsuffix='_dow')

    df = df.dropna().reset_index(drop=True)
   
    # Ensure all feature columns are numeric (float64) for XGBoost compatibility
    for col in FEATURE_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    return df

FEATURE_COLS = [
    'day_of_week', 'month', 'week_of_year', 'is_weekend',
    'is_month_start', 'is_month_end', 'was_on_promotion',
    'lag_1d', 'lag_2d', 'lag_3d', 'lag_7d', 'lag_14d', 'lag_21d',
    'rolling_mean_7d', 'rolling_std_7d', 'rolling_mean_14d',
    'rolling_mean_28d', 'rolling_max_7d', 'rolling_min_7d',
    'ewm_7d', 'ewm_14d', 'dow_avg'
]
TARGET_COL = 'quantity_sold'

if __name__ == "__main__":
    df = load_sales(product_id=1)
    df_feat = build_features(df)
    print(f"✅ Features built: {df_feat.shape[0]} rows x {df_feat.shape[1]} columns")
    print(df_feat[FEATURE_COLS].tail(3))