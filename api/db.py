import psycopg2
import psycopg2.extras
import os
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    return psycopg2.connect(
        os.getenv("DATABASE_URL"),
        cursor_factory=psycopg2.extras.RealDictCursor
    )

def test_connection():
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) as count FROM products;")
        result = cur.fetchone()
        conn.close()
        print(f"✅ DB connected! Products in table: {result['count']}")
    except Exception as e:
        print(f"❌ DB connection failed: {e}")

if __name__ == "__main__":
    test_connection()