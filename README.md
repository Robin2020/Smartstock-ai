# 🧠 SmartStock AI — Retail Demand Forecasting & Inventory Optimization

> **AI-powered demand forecasting for perishable goods in retail supply chains.**  
> Built with XGBoost, FastAPI, PostgreSQL, Redis, and React.

---

## 📌 Project Overview

Retail stores commonly rely on manual or static methods to estimate product demand, leading to:
- 🗑️ **Overstocking** — perishables expire before sale (avg 22% waste)
- 📉 **Understocking** — lost sales during weekend/seasonal demand spikes
- 💸 **Inefficient planning** — static par levels ignore real-world signals

**SmartStock AI** solves this by replacing manual estimation with a machine learning pipeline that:
- Forecasts daily demand per SKU for the next 7 days
- Generates automated reorder recommendations
- Flags overstock situations before expiry windows close
- Provides confidence intervals so buyers understand forecast uncertainty

### 📊 Results (simulated on 18 months of retail data)
| Metric | Manual Method | SmartStock AI | Improvement |
|--------|-------------|--------------|-------------|
| Forecast Accuracy | ~72% | ~93% | +21pp |
| Monthly Waste Cost | €12,200 | €3,800 | −69% |
| Lost Sales | €11,400 | €7,200 | −37% |
| Total Inventory Cost | €27,400 | €12,600 | **−54%** |

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        SmartStock AI                        │
├──────────────┬──────────────┬──────────────┬───────────────┤
│  Data Layer  │  ML Pipeline │  API Layer   │   Frontend    │
│              │              │              │               │
│ PostgreSQL   │  Feature     │  FastAPI     │  React +      │
│ (5 tables)   │  Engineering │  REST API    │  Recharts     │
│              │              │  6 endpoints │               │
│ 2,740 rows   │  XGBoost     │              │  Live         │
│ sales data   │  Ensemble    │  Redis cache │  Dashboard    │
│              │              │              │               │
│ External     │  22 features │  Auto docs   │  Forecast     │
│ signals      │  per SKU/day │  /docs       │  charts       │
└──────────────┴──────────────┴──────────────┴───────────────┘
         ↕                           ↕
   Celery + Redis              PostgreSQL
   (scheduled jobs)            (forecasts saved)
```

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Database** | PostgreSQL 18 | Sales data, forecasts, products |
| **Cache** | Redis 7 | Forecast caching (1hr TTL) |
| **ML Models** | XGBoost + scikit-learn | Demand forecasting |
| **Feature Store** | Pandas + NumPy | 22-feature pipeline per SKU |
| **Backend API** | FastAPI + Uvicorn | REST endpoints |
| **Task Queue** | Celery | Weekly retraining, daily forecasts |
| **Frontend** | React + Vite | Live dashboard |
| **Charts** | Recharts | Forecast visualisation |
| **Containerisation** | Docker + Compose | One-command deployment |

---

## 📁 Project Structure

```
smartstock-ai/
│
├── api/
│   ├── __init__.py
│   ├── db.py                  # PostgreSQL connection & helpers
│   └── main.py                # FastAPI app — all 6 endpoints
│
├── ml/
│   ├── __init__.py
│   ├── features.py            # Feature engineering pipeline (22 features)
│   ├── train_xgb.py           # XGBoost training with TimeSeriesSplit CV
│   ├── train_lstm.py          # LSTM model (optional, for temporal patterns)
│   └── predict.py             # 7-day forecast inference + confidence bands
│
├── tasks/
│   └── retrain.py             # Celery tasks — weekly retrain, daily forecast
│
├── scripts/
│   └── generate_seed_data.py  # 18 months of realistic synthetic sales data
│
├── models/                    # Saved .joblib model files (git-ignored)
│   ├── xgb_product_1.joblib
│   ├── xgb_product_2.joblib
│   └── ...
│
├── smartstock-frontend/       # React app (Vite)
│   └── src/
│       └── App.jsx            # Full dashboard UI
│
├── .env                       # Environment variables (git-ignored)
├── .gitignore
├── docker-compose.yaml         # Full stack orchestration
├── Dockerfile                 # API container
├── requirements.txt           # Python dependencies
└── README.md
```

---

## ⚙️ Prerequisites

Make sure you have these installed:

| Tool | Version | Download |
|------|---------|----------|
| Python | 3.11+ | python.org |
| Node.js | 20+ (LTS) | nodejs.org |
| PostgreSQL | 15+ | postgresql.org |
| Redis | 7+ | redis.io |
| Docker Desktop | Latest | docker.com |
| Git | Latest | git-scm.com |

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/VinaySankar20/smartstock-ai.git
cd smartstock-ai
```

### 2. Create and activate virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/smartstock
REDIS_URL=redis://localhost:6379
SLACK_WEBHOOK_URL=        # optional — for alert notifications
```

> ⚠️ Never commit your `.env` file. It is already in `.gitignore`.

### 5. Set up the database

Open pgAdmin or psql and run:

```sql
CREATE DATABASE smartstock;
```

Then connect to it and run the schema:

```sql
\c smartstock

CREATE TABLE IF NOT EXISTS products (
  id SERIAL PRIMARY KEY,
  sku VARCHAR(50) UNIQUE NOT NULL,
  name VARCHAR(200),
  category VARCHAR(100),
  shelf_life_days INT,
  unit VARCHAR(20),
  reorder_lead_days INT
);

CREATE TABLE IF NOT EXISTS daily_sales (
  id SERIAL PRIMARY KEY,
  product_id INT REFERENCES products(id),
  sale_date DATE NOT NULL,
  quantity_sold DECIMAL(10,2),
  quantity_wasted DECIMAL(10,2),
  stock_level_eod DECIMAL(10,2),
  unit_price DECIMAL(8,2),
  was_on_promotion BOOLEAN DEFAULT FALSE,
  UNIQUE(product_id, sale_date)
);

CREATE TABLE IF NOT EXISTS external_signals (
  signal_date DATE NOT NULL,
  temperature_celsius DECIMAL(5,2),
  precipitation_mm DECIMAL(6,2),
  is_public_holiday BOOLEAN,
  event_name VARCHAR(200),
  day_of_week SMALLINT,
  week_of_year SMALLINT
);

CREATE TABLE IF NOT EXISTS forecasts (
  id SERIAL PRIMARY KEY,
  product_id INT REFERENCES products(id),
  forecast_date DATE,
  predicted_qty DECIMAL(10,2),
  lower_bound DECIMAL(10,2),
  upper_bound DECIMAL(10,2),
  model_version VARCHAR(50),
  created_at TIMESTAMP DEFAULT NOW(),
  CONSTRAINT forecasts_unique UNIQUE (product_id, forecast_date)
);

CREATE TABLE IF NOT EXISTS reorder_actions (
  id SERIAL PRIMARY KEY,
  product_id INT REFERENCES products(id),
  recommended_qty DECIMAL(10,2),
  urgency VARCHAR(20),
  reason TEXT,
  created_at TIMESTAMP DEFAULT NOW(),
  actioned BOOLEAN DEFAULT FALSE
);
```

Insert the 5 seed products:

```sql
INSERT INTO products (sku, name, category, shelf_life_days, unit, reorder_lead_days) VALUES
('MILK-001', 'Whole Milk',      'dairy',   5,  'L',     1),
('CHKN-001', 'Chicken Breast',  'meat',    4,  'kg',    1),
('SPCH-001', 'Baby Spinach',    'produce', 3,  'kg',    1),
('BRED-001', 'Sourdough Bread', 'bakery',  4,  'units', 1),
('YOGT-001', 'Greek Yogurt',    'dairy',   7,  'units', 2);
```

### 6. Generate synthetic sales data

```bash
python scripts/generate_seed_data.py
```

Expected output:
```
✅ Product 1: 548 days inserted
✅ Product 2: 548 days inserted
✅ Product 3: 548 days inserted
✅ Product 4: 548 days inserted
✅ Product 5: 548 days inserted

🎉 Done! Total rows inserted: 2740
```

### 7. Train the ML models

```bash
python ml/train_xgb.py
```

Expected output:
```
🔧 Training XGBoost for product 1...
   Fold 1: MAPE = 0.071 (92.9% accuracy)
   Fold 2: MAPE = 0.068 (93.2% accuracy)
   ...
   ✅ Avg Accuracy: ~93%
   💾 Model saved: models/xgb_product_1.joblib
...
🎉 All models trained and saved!
```

### 8. Test predictions

```bash
python ml/predict.py
```

### 9. Start the API

```bash
uvicorn api.main:app --reload --port 8000
```

### 10. Start the frontend

Open a second terminal:

```bash
cd smartstock-frontend
npm install
npm run dev
```

---

## 🌐 Running the App

| Service | URL |
|---------|-----|
| **React Dashboard** | http://localhost:5173 |
| **FastAPI Backend** | http://localhost:8000 |
| **API Docs (Swagger)** | http://localhost:8000/docs |
| **API Docs (ReDoc)** | http://localhost:8000/redoc |

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Health check |
| `GET` | `/products` | List all products |
| `GET` | `/inventory` | Current stock levels + status |
| `GET` | `/forecast/{product_id}` | 7-day AI forecast with confidence bands |
| `GET` | `/recommendations` | AI-generated reorder/markdown actions |
| `GET` | `/summary` | Dashboard summary counts |

### Example response — `/forecast/1`

```json
{
  "product_id": 1,
  "forecast": [
    {
      "day_offset": 1,
      "date": "2026-05-28",
      "predicted": 212.4,
      "lower": 185.1,
      "upper": 239.7
    },
    ...
  ]
}
```

### Example response — `/recommendations`

```json
[
  {
    "product": "Baby Spinach",
    "urgency": "critical",
    "action": "reorder",
    "quantity": 351.3,
    "reason": "Only 0.6d of stock left. 7-day demand: 384 kg."
  },
  {
    "product": "Sourdough Bread",
    "urgency": "low",
    "action": "markdown",
    "quantity": 0,
    "reason": "Overstocked — apply 15-20% markdown to clear."
  }
]
```

---

## 🤖 ML Model Details

### Feature Engineering (22 features per SKU per day)

| Category | Features |
|----------|----------|
| **Calendar** | day_of_week, month, week_of_year, is_weekend, is_month_start, is_month_end |
| **Lag** | lag_1d, lag_2d, lag_3d, lag_7d, lag_14d, lag_21d |
| **Rolling stats** | rolling_mean_7d, rolling_std_7d, rolling_mean_14d, rolling_mean_28d, rolling_max_7d, rolling_min_7d |
| **Weighted** | ewm_7d, ewm_14d |
| **Contextual** | dow_avg, was_on_promotion |

### Model Architecture

```
Input features (22) 
       ↓
  XGBoost Regressor
  • n_estimators: 400
  • max_depth: 6
  • learning_rate: 0.05
  • subsample: 0.8
       ↓
  Point forecast + 80% confidence interval
  (±1.28σ based on rolling 28-day std)
       ↓
  7-day forecast array
```

### Validation Strategy

- **TimeSeriesSplit** cross-validation (5 folds) — never shuffles time series
- **Metric:** Mean Absolute Percentage Error (MAPE)
- **Target:** MAPE < 0.08 (>92% accuracy)
- Models retrained every Sunday at 2am via Celery Beat

---

## 🐳 Docker Deployment

Run the entire stack with one command:

```bash
docker-compose up --build
```

This starts:
- FastAPI API on port 8000
- PostgreSQL on port 5432
- Redis on port 6379
- Celery worker (background jobs)
- Celery Beat (scheduler)

To stop:
```bash
docker-compose down
```

---

## ☁️ Deploy to Railway (Free)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up
```

Your API will be live at a public URL in under 5 minutes.

---

## 📅 Automated Scheduling (Celery)

| Task | Schedule | Description |
|------|----------|-------------|
| `retrain_all_models` | Every Sunday 2:00am | Retrains XGBoost on latest 18mo data |
| `run_daily_forecasts` | Every day 5:00am | Generates and saves next 7-day forecasts |

Start the worker and scheduler:

```bash
# Terminal 1 — Worker
celery -A tasks.retrain worker --loglevel=info

# Terminal 2 — Scheduler
celery -A tasks.retrain beat --loglevel=info
```

---

## 🔮 Roadmap & Future Improvements

- [ ] **LSTM ensemble** — add PyTorch temporal model for stronger seasonal patterns
- [ ] **Weather API integration** — OpenWeatherMap free tier as live demand signal
- [ ] **Supplier API** — real-time lead time variability from supplier webhooks
- [ ] **User authentication** — JWT login for store managers
- [ ] **Multi-store support** — extend schema to handle store_id dimension
- [ ] **Mobile app** — React Native version with push alerts
- [ ] **Event calendar** — integrate local events (sports, concerts) as demand signals
- [ ] **A/B testing** — compare model versions before full rollout
- [ ] **Explainability** — SHAP values to explain each forecast to buyers

---

## 🐛 Troubleshooting

| Problem | Fix |
|---------|-----|
| `psycopg2 connection refused` | Check PostgreSQL is running and password in `.env` is correct |
| `redis connection refused` | Start Redis: `redis-server` (Mac/Linux) or via WSL (Windows) |
| `ModuleNotFoundError` | Activate venv: `venv\Scripts\activate` (Windows) |
| `model file not found` | Run `python ml/train_xgb.py` first |
| Frontend blank / loading forever | Ensure API is running on port 8000 |
| `numpy type` SQL error | All numpy values must be cast to `float()` / `int()` before DB insert |

---

## 👥 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/weather-signals`
3. Commit your changes: `git commit -m "Add OpenWeatherMap integration"`
4. Push to branch: `git push origin feature/weather-signals`
5. Open a Pull Request

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

## 🙏 Acknowledgements

- **XGBoost** — Chen & Guestrin, 2016
- **FastAPI** — Sebastián Ramírez
- **Recharts** — recharts.org
- **scikit-learn** — Pedregosa et al.
- Built as part of **IAI Operational Excellence** coursework — AI-Based Supply Chain Optimization

---

<div align="center">
  <strong>SmartStock AI</strong> · XGBoost Demand Forecasting · FastAPI + React<br/>
  Built with ❤️ for smarter retail supply chains
</div>
