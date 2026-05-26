import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import redis, json
from datetime import date
from api.db import get_connection
from ml.features import load_sales
from ml.predict import predict_7day

app = FastAPI(title="SmartStock AI API")

app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

# Redis cache (optional — won't crash if Redis is off)
try:
    cache = redis.Redis(host='localhost', port=6379, decode_responses=True)
    cache.ping()
    REDIS_ON = True
except:
    REDIS_ON = False
    print("⚠️  Redis not available — caching disabled")

# ── Helper: save forecasts to DB ───────────────────────────
def save_forecasts(product_id: int, forecasts: list):
    conn = get_connection()
    cur  = conn.cursor()
    for f in forecasts:
        cur.execute("""
            INSERT INTO forecasts
                (product_id, forecast_date, predicted_qty, lower_bound, upper_bound, model_version)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
        """, (product_id, f['date'], float(f['predicted']), float(f['lower']), float(f['upper']), 'xgb_v1'))
    conn.commit()
    conn.close()

# ── Helper: classify stock status ─────────────────────────
def classify_status(days_remaining: float, shelf_life: int) -> str:
    ratio = days_remaining / shelf_life
    if ratio < 0.2:  return 'critical'
    if ratio < 0.5:  return 'warning'
    if ratio > 1.2:  return 'overstock'
    return 'ok'

# ── GET /products ──────────────────────────────────────────
@app.get("/products")
def get_products():
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("SELECT id, name, sku, category, unit, shelf_life_days FROM products ORDER BY id")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ── GET /forecast/{product_id} ─────────────────────────────
@app.get("/forecast/{product_id}")
def get_forecast(product_id: int):
    cache_key = f"forecast:{product_id}:{date.today()}"

    if REDIS_ON:
        cached = cache.get(cache_key)
        if cached:
            return json.loads(cached)

    forecasts = predict_7day(product_id)
    save_forecasts(product_id, forecasts)

    result = {"product_id": product_id, "forecast": forecasts}

    if REDIS_ON:
        cache.setex(cache_key, 3600, json.dumps(result))

    return result

# ── GET /inventory ─────────────────────────────────────────
@app.get("/inventory")
def get_inventory():
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("""
        SELECT p.id, p.name, p.sku, p.shelf_life_days, p.unit,
               s.stock_level_eod
        FROM products p
        JOIN daily_sales s ON s.product_id = p.id
        WHERE s.sale_date = (
            SELECT MAX(sale_date) FROM daily_sales WHERE product_id = p.id
        )
        ORDER BY p.id
    """)
    rows = cur.fetchall()
    conn.close()

    inventory = []
    for r in rows:
        # Get tomorrow's forecast
        try:
            fc = get_forecast(r['id'])
            tomorrow_demand = fc['forecast'][0]['predicted']
        except:
            tomorrow_demand = 1

        days_remaining = round(float(r['stock_level_eod']) / tomorrow_demand, 1) if tomorrow_demand > 0 else 99
        status = classify_status(days_remaining, r['shelf_life_days'])

        inventory.append({
            "product_id":    r['id'],
            "name":          r['name'],
            "sku":           r['sku'],
            "unit":          r['unit'],
            "stock":         float(r['stock_level_eod']),
            "days_remaining": days_remaining,
            "shelf_life":    r['shelf_life_days'],
            "status":        status
        })
    return inventory

# ── GET /recommendations ───────────────────────────────────
@app.get("/recommendations")
def get_recommendations():
    inventory = get_inventory()
    recs = []

    for item in inventory:
        fc = get_forecast(item['product_id'])
        total_7d = sum(f['predicted'] for f in fc['forecast'])

        if item['status'] == 'critical':
            order_qty = round(total_7d - item['stock'], 1)
            recs.append({
                "product":  item['name'],
                "urgency":  "critical",
                "action":   "reorder",
                "quantity": max(0, order_qty),
                "reason":   f"Only {item['days_remaining']}d of stock left. 7-day demand: {round(total_7d)} {item['unit']}."
            })
        elif item['status'] == 'warning':
            recs.append({
                "product":  item['name'],
                "urgency":  "high",
                "action":   "reorder",
                "quantity": round(total_7d * 0.5, 1),
                "reason":   f"Stock running low ({item['days_remaining']}d). Reorder soon."
            })
        elif item['status'] == 'overstock':
            recs.append({
                "product":  item['name'],
                "urgency":  "low",
                "action":   "markdown",
                "quantity": 0,
                "reason":   f"Overstocked — {item['days_remaining']}d coverage. Apply 15-20% markdown to clear."
            })

    priority = {'critical': 0, 'high': 1, 'normal': 2, 'low': 3}
    return sorted(recs, key=lambda x: priority.get(x['urgency'], 9))

# ── GET /summary ───────────────────────────────────────────
@app.get("/summary")
def get_summary():
    inventory  = get_inventory()
    recs       = get_recommendations()
    total      = len(inventory)
    critical   = sum(1 for i in inventory if i['status'] == 'critical')
    warning    = sum(1 for i in inventory if i['status'] == 'warning')
    overstock  = sum(1 for i in inventory if i['status'] == 'overstock')
    ok         = sum(1 for i in inventory if i['status'] == 'ok')
    return {
        "total_products": total,
        "critical":       critical,
        "warning":        warning,
        "overstock":      overstock,
        "ok":             ok,
        "total_alerts":   len(recs)
    }

# ── Root health check ──────────────────────────────────────
@app.get("/")
def root():
    return {"status": "SmartStock AI is running ✅"}