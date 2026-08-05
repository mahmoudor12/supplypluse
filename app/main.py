from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import engine, Base
from app.routers import dashboard, suppliers, orders

# Datenbank-Tabellen automatisch erstellen (für MVP)
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🔧 Initialisiere Datenbank...")
    Base.metadata.create_all(bind=engine)
    print("✅ Datenbank bereit.")
    yield
    print("🛑 Fahre herunter...")

app = FastAPI(
    title="SupplyPulse API",
    description="Proaktives Lieferanten-Command-Center",
    version="1.0.0",
    lifespan=lifespan
)

# CORS für Frontend (React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Für Produktion auf konkrete URLs einschränken!
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router einbinden
app.include_router(dashboard.router)
app.include_router(suppliers.router)
app.include_router(orders.router)

@app.get("/")
def root():
    return {"message": "SupplyPulse Backend läuft! Gehe zu /docs für Swagger."}