import re
import imaplib
import email
from datetime import datetime, date
from dateutil import parser as date_parser
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import IncomingEmail, PurchaseOrder, OrderStatusHistory, Supplier
from app.tasks.worker import celery_app

def extract_text_from_html(html_content):
    soup = BeautifulSoup(html_content, "lxml")
    return soup.get_text(separator=" ", strip=True)

@celery_app.task
def parse_incoming_emails():
    db: Session = SessionLocal()
    
    # --- IMAP Verbindung zu Gmail (Ihre Daten) ---
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login("mahmoudor.de@gmail.com", "HIER_NEUES_APP_PASSWORT_EINFUEGEN")  # <-- HIER ANPASSEN!
        mail.select("INBOX")
        
        # Suche nach ungelesenen Mails mit relevanten Betreffen
        status, ids = mail.search(None, '(UNSEEN SUBJECT "Liefertermin" OR SUBJECT "ETA" OR SUBJECT "Versand" OR SUBJECT "Bestellung" OR SUBJECT "PO")')
        
        if status != "OK":
            mail.close()
            mail.logout()
            return "Keine neuen Mails gefunden"
            
        for email_id in ids[0].split():
            status, msg_data = mail.fetch(email_id, "(RFC822)")
            raw_email = email.message_from_bytes(msg_data[0][1])
            
            subject = raw_email.get("Subject", "")
            body_plain = ""
            body_html = ""
            
            # Extrahiere Text (Plain & HTML)
            if raw_email.is_multipart():
                for part in raw_email.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get("Content-Disposition"))
                    
                    if "attachment" in content_disposition:
                        continue
                    try:
                        payload = part.get_payload(decode=True).decode("utf-8", errors="ignore")
                    except:
                        continue
                        
                    if content_type == "text/plain":
                        body_plain += payload
                    elif content_type == "text/html":
                        body_html += payload
            else:
                try:
                    body_plain = raw_email.get_payload(decode=True).decode("utf-8", errors="ignore")
                except:
                    pass
            
            # Fallback: HTML in Klartext umwandeln
            if not body_plain and body_html:
                body_plain = extract_text_from_html(body_html)
            
            full_text = subject + " " + body_plain
            
            # --- REGEX: Bestellnummer finden (5-8 stellig, z.B. 123456 oder PO-7890) ---
            order_match = re.search(r'(?:Bestellung|PO|Order|#)?\s*([A-Z0-9]{5,10})', full_text, re.IGNORECASE)
            
            # --- REGEX: Datum finden (verschiedene Formate) ---
            date_match = re.search(r'(\d{2}\.\d{2}\.\d{4})', full_text) or \
                         re.search(r'(\d{4}-\d{2}-\d{2})', full_text) or \
                         re.search(r'(\d{2}/\d{2}/\d{4})', full_text)
            
            if order_match and date_match:
                found_order_num = order_match.group(1)
                try:
                    parsed_date = date_parser.parse(date_match.group(1), dayfirst=True).date()
                except:
                    parsed_date = None
                
                # Datenbank-Update
                order = db.query(PurchaseOrder).filter(PurchaseOrder.order_number == found_order_num).first()
                
                if order and parsed_date:
                    # Historie schreiben
                    history = OrderStatusHistory(
                        order_id=order.id,
                        status=order.current_status,
                        change_reason=f"Neue ETA via Parser: {parsed_date}"
                    )
                    db.add(history)
                    
                    # Bestellung aktualisieren
                    order.confirmed_delivery_date = parsed_date
                    # Heuristik: Status automatisch setzen
                    if "Zoll" in full_text:
                        order.current_status = "customs"
                    elif "versendet" in full_text or "shipped" in full_text.lower():
                        order.current_status = "shipped"
                    elif "Verzögerung" in full_text or "delay" in full_text.lower():
                        order.current_status = "delayed"
                    
                    order.last_status_update = datetime.now()
                    db.add(order)
                    
                    # Rohmail speichern
                    email_log = IncomingEmail(
                        supplier_id=order.supplier_id,
                        subject=subject[:255],
                        body=full_text[:1000],
                        parsed_eta=parsed_date,
                        matched_order_number=found_order_num,
                        is_processed=True
                    )
                    db.add(email_log)
                    db.commit()
                    print(f"✅ Bestellung {found_order_num} aktualisiert auf {parsed_date}")
            else:
                # Unbekannte Mail speichern (zur manuellen Nachbearbeitung)
                email_log = IncomingEmail(
                    subject=subject[:255],
                    body=full_text[:1000],
                    is_processed=False
                )
                db.add(email_log)
                db.commit()
        
        mail.close()
        mail.logout()
        return "Parsing abgeschlossen"
        
    except Exception as e:
        print(f"❌ IMAP-Fehler: {e}")
        return f"Fehler: {e}"
    finally:
        db.close()