import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from datetime import date, timedelta
from api.db import get_connection

BASE_DEMAND = {1: 210, 2: 100, 3: 60, 4: 320, 5: 80}
UNIT_PRICE  = {1: 1.2,  2: 8.5, 3: 3.2, 4: 2.8, 5: 1.5}

def generate_sales_for_product(product_id, days=548):
    records = []
    base    = BASE_DEMAND[product_id]
    price   = UNIT_PRICE[product_id]

    for i in range(days, 0, -1):
        sale_date = date.today() - timedelta(days=i)
        dow       = sale_date.weekday()
        week      = sale_date.isocalendar()[1]

        dow_factor = {0:0.88, 1:0.85, 2:0.90,
                      3:0.95, 4:1.10, 5:1.35, 6:1.25}[dow]

        seasonal   = 1 + 0.15 * np.sin(2 * np.pi * week / 52)
        promo      = dow == 4 and np.random.random() < 0.20
        promo_boost= 1.25 if promo else 1.0
        noise      = np.random.normal(1.0, 0.07)

        qty_sold   = max(1.0, round(float(base * dow_factor * seasonal * promo_boost * noise), 1))
        qty_wasted = round(float(qty_sold * np.random.uniform(0.02, 0.12)), 1)
        stock_eod  = round(float(qty_sold * np.random.uniform(0.3, 0.8)), 1)

        records.append({
            "product_id":       int(product_id),
            "sale_date":        sale_date,
            "quantity_sold":    qty_sold,
            "quantity_wasted":  qty_wasted,
            "stock_level_eod":  stock_eod,
            "unit_price":       float(price),
            "was_on_promotion": bool(promo)
        })
    return records

def seed_all():
    conn = get_connection()
    cur  = conn.cursor()

    cur.execute("DELETE FROM daily_sales;")

    total = 0
    for product_id in BASE_DEMAND:
        records = generate_sales_for_product(product_id)
        for r in records:
            cur.execute("""
                INSERT INTO daily_sales
                    (product_id, sale_date, quantity_sold, quantity_wasted,
                     stock_level_eod, unit_price, was_on_promotion)
                VALUES
                    (%(product_id)s, %(sale_date)s, %(quantity_sold)s,
                     %(quantity_wasted)s, %(stock_level_eod)s,
                     %(unit_price)s, %(was_on_promotion)s)
                ON CONFLICT (product_id, sale_date) DO NOTHING;
            """, r)
        total += len(records)
        print(f"✅ Product {product_id}: {len(records)} days inserted")

    conn.commit()
    conn.close()
    print(f"\n🎉 Done! Total rows inserted: {total}")

if __name__ == "__main__":
    seed_all()