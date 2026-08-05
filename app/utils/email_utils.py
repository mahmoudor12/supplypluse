import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings

def send_email(recipient: str, subject: str, body: str) -> bool:
    """
    Sendet eine E-Mail über Ihr Gmail-Konto.
    """
    try:
        msg = MIMEMultipart()
        msg['From'] = settings.SMTP_FROM
        msg['To'] = recipient
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT)
        server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
        
        print(f"✅ E-Mail gesendet an {recipient}")
        return True
    except Exception as e:
        print(f"❌ Fehler beim Senden: {e}")
        return False