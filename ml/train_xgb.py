import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import joblib
import numpy as np
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_percentage_error
import xgboost as xgb
from ml.features import load_sales, build_features, FEATURE_COLS, TARGET_COL

def train_xgb(product_id: int):
    print(f"\n🔧 Training XGBoost for product {product_id}...")

    df = load_sales(product_id, days=548)
    df = build_features(df)

    X = df[FEATURE_COLS]
    y = df[TARGET_COL]

    # Time-series cross validation — never shuffle!
    tscv  = TimeSeriesSplit(n_splits=5)
    mapes = []

    for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
        X_tr, X_val = X.iloc[train_idx], X.iloc[val_idx]
        y_tr, y_val = y.iloc[train_idx], y.iloc[val_idx]

        model = xgb.XGBRegressor(
            n_estimators=400,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            verbosity=0
        )
        model.fit(X_tr, y_tr,
                  eval_set=[(X_val, y_val)],
                  verbose=False)

        preds = model.predict(X_val)
        mape  = mean_absolute_percentage_error(y_val, preds)
        mapes.append(mape)
        print(f"   Fold {fold+1}: MAPE = {mape:.4f} ({round((1-mape)*100, 1)}% accuracy)")

    avg_mape = sum(mapes) / len(mapes)
    print(f"   ✅ Avg MAPE: {avg_mape:.4f} | Accuracy: {round((1-avg_mape)*100,1)}%")

    # Final model trained on ALL data
    final_model = xgb.XGBRegressor(
        n_estimators=400, max_depth=6,
        learning_rate=0.05, subsample=0.8,
        colsample_bytree=0.8, random_state=42,
        verbosity=0
    )
    final_model.fit(X, y)

    os.makedirs("models", exist_ok=True)
    path = f"models/xgb_product_{product_id}.joblib"
    joblib.dump(final_model, path)
    print(f"   💾 Model saved: {path}")
    return final_model

if __name__ == "__main__":
    for pid in [1, 2, 3, 4, 5]:
        train_xgb(pid)
    print("\n🎉 All models trained and saved!")