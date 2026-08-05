from celery import Celery
from celery.schedules import crontab
from app.config import settings

celery_app = Celery(
    "supplypulse",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Europe/Berlin",
    enable_utc=True,
    task_track_started=True,
)

# Celery Beat Schedule (Periodische Tasks)
celery_app.conf.beat_schedule = {
    # 1. E-Mails alle 15 Minuten parsen
    "parse_incoming_emails": {
        "task": "app.tasks.email_parser.parse_incoming_emails",
        "schedule": crontab(minute="*/15"),
    },
    # 2. Täglichen Digest um 6:45 Uhr senden
    "send_daily_digest": {
        "task": "app.tasks.alerts.send_daily_digest",
        "schedule": crontab(hour=6, minute=45),
    },
}

# Automatisches Aufspüren der Tasks (wichtig für Autodiscover)
celery_app.autodiscover_tasks(["app.tasks"])