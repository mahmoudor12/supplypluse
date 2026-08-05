import requests
from datetime import date, datetime, timedelta
from sqlalchemy import func, and_

from app.database import SessionLocal
from app.models import PurchaseOrder, Supplier, Alert
from app.utils.email_utils import send_email
from app.tasks.worker import celery_app
from app.config import settings

@celery_app.task
def send_daily_digest():
    db = SessionLocal()
    today = date.today()
    
    # Alle überfälligen Bestellungen + heute fällige (nicht abgeschlossen)
    critical_orders = db.query(PurchaseOrder).join(Supplier).filter(
        and_(
            PurchaseOrder.planned_delivery_date <= today,
            PurchaseOrder.current_status != "completed"
        )
    ).all()
    
    if not critical_orders:
        return "✅ Keine kritischen Bestellungen heute."
    
    # Nachricht für Teams/Slack
    slack_message = "🚨 **SupplyPulse - Täglicher Lieferreport** 🚨\n"
    email_body = "Guten Morgen,\n\nfolgende Bestellungen sind kritisch:\n\n"
    
    for order in critical_orders:
        days_delayed = (today - order.planned_delivery_date).days
        status_emoji = "🔴" if days_delayed > 0 else "🟡"
        line = f"{status_emoji} {order.order_number} | {order.supplier.name} | Geplant: {order.planned_delivery_date} | Status: {order.current_status}"
        slack_message += f"- {line}\n"
        email_body += f"{line}\n"
        
        # Alert in DB speichern
        alert = Alert(
            order_id=order.id,
            alert_type="overdue" if days_delayed > 0 else "critical_today",
            message=f"Bestellung {order.order_number} ist {'überfällig' if days_delayed > 0 else 'heute fällig'}!",
            is_sent=False
        )
        db.add(alert)
    
    db.commit()
    
    # 1. An Teams/Slack senden (Webhook)
    try:
        slack_webhook = "https://hooks.slack.com/services/YOUR/WEBHOOK"  # <-- HIER ANPASSEN
        requests.post(slack_webhook, json={"text": slack_message})
        print("✅ Slack-Benachrichtigung gesendet")
    except Exception as e:
        print(f"❌ Slack-Fehler: {e}")
    
    # 2. An Produktionsleiter per E-Mail senden
    send_email(
        recipient="produktionsleiter@ihre-firma.de",  # <-- HIER ANPASSEN
        subject=f"🚨 Lieferreport - {today.strftime('%d.%m.%Y')}",
        body=email_body + f"\n\nBitte prüfen Sie die Bestellungen im Dashboard.\nVerlustrisiko heute: ca. {len(critical_orders) * 8 * settings.MACHINE_HOURLY_COST:.2f} €"
    )
    
    db.close()
    return f"Alarme für {len(critical_orders)} Bestellungen gesendet."