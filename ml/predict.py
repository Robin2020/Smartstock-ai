import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import joblib
import numpy as np
import pandas as pd
from datetime import date, timedelta
from ml.features import load_sales, build_features, FEATURE_COLS

def predict_7day(product_id: int):
    model_path = f"models/xgb_product_{product_id}.joblib"
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"No model found at {model_path}. Run train_xgb.py first.")

    model = joblib.load(model_path)
    df    = load_sales(product_id, days=60)
    df    = build_features(df)

    rolling_std = df['quantity_sold'].tail(28).std()
    forecasts   = []

    for day_offset in range(1, 8):
        last_row  = df.iloc[-1].copy()
        feat_dict = {}

        target_date = date.today() + timedelta(days=day_offset)
        feat_dict['day_of_week']    = target_date.weekday()
        feat_dict['month']          = target_date.month
        feat_dict['week_of_year']   = int(target_date.isocalendar()[1])
        feat_dict['is_weekend']     = int(target_date.weekday() >= 5)
        feat_dict['is_month_start'] = int(target_date.day == 1)
        feat_dict['is_month_end']   = int(target_date.day >= 28)
        feat_dict['was_on_promotion'] = 0

        # Use last known values for lag/rolling features
        for col in FEATURE_COLS:
            if col not in feat_dict:
                feat_dict[col] = float(last_row.get(col, 0))

        feat_df  = pd.DataFrame([feat_dict])[FEATURE_COLS]
        pred     = float(model.predict(feat_df)[0])
        margin   = 1.28 * rolling_std  # 80% confidence interval

        forecasts.append({
            'day_offset':  day_offset,
            'date':        target_date.isoformat(),
            'predicted':   round(pred, 1),
            'lower':       round(max(0, pred - margin), 1),
            'upper':       round(pred + margin, 1)
        })

    return forecasts

if __name__ == "__main__":
    from api.db import get_connection
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("SELECT id, name FROM products ORDER BY id")
    products = cur.fetchall()
    conn.close()

    for p in products:
        print(f"\n📦 {p['name']} (id={p['id']})")
        forecasts = predict_7day(p['id'])
        for f in forecasts:
            print(f"   {f['date']}: {f['predicted']} units  [{f['lower']} – {f['upper']}]")