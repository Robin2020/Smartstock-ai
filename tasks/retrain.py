import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from celery import Celery
from celery.schedules import crontab

app = Celery('smartstock', broker='redis://localhost:6379/0')

app.conf.beat_schedule = {
    'retrain-weekly': {
        'task': 'tasks.retrain.retrain_all_models',
        'schedule': crontab(hour=2, minute=0, day_of_week='sunday')
    },
    'daily-forecast': {
        'task': 'tasks.retrain.run_daily_forecasts',
        'schedule': crontab(hour=5, minute=0)
    },
}

@app.task
def retrain_all_models():
    from ml.train_xgb import train_xgb
    for pid in [1, 2, 3, 4, 5]:
        train_xgb(pid)
        print(f"✅ Retrained product {pid}")

@app.task
def run_daily_forecasts():
    from ml.predict import predict_7day
    for pid in [1, 2, 3, 4, 5]:
        predict_7day(pid)
        print(f"✅ Forecast generated for product {pid}")