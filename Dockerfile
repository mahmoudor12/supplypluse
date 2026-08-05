FROM python:3.12-slim

# Arbeitsverzeichnis setzen
WORKDIR /app

# Systemabhängigkeiten für psycopg2-binary & lxml installieren
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    libxml2-dev \
    libxslt-dev \
    && rm -rf /var/lib/apt/lists/*

# Kopiere die requirements.txt zuerst (für besseren Caching)
COPY requirements.txt .

# Installiere alle Python-Pakete
RUN pip install --no-cache-dir -r requirements.txt

# Kopiere den gesamten Backend-Code
COPY . .

# Port für FastAPI freigeben
EXPOSE 8000

# Startbefehl (überschrieben durch docker-compose, aber als Fallback)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]