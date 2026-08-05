from fastapi import APIRouter, Depends
from sqlalchemy import func, and_
from sqlalchemy.orm import Session
from datetime import date, timedelta

from app.database import get_db
from app.models import PurchaseOrder, Supplier
from app.schemas import DashboardResponse, DashboardKPIs, CriticalOrderItem
from app.config import settings

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/overview", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db)):
    today = date.today()
    next_week = today + timedelta(days=7)
    hourly_rate = settings.MACHINE_HOURLY_COST
    
    # 1. KPIs berechnen
    due_today = db.query(PurchaseOrder).filter(
        PurchaseOrder.planned_delivery_date == today,
        PurchaseOrder.current_status != "completed"
    ).count()
    
    overdue = db.query(PurchaseOrder).filter(
        PurchaseOrder.planned_delivery_date < today,
        PurchaseOrder.current_status != "completed"
    ).count()
    
    at_risk = db.query(PurchaseOrder).filter(
        PurchaseOrder.planned_delivery_date.between(today, next_week),
        PurchaseOrder.current_status == "ordered"
    ).count()
    
    estimated_loss = round(overdue * 8 * hourly_rate, 2)
    
    # 2. Kritische Bestellungen (Überfällig + Risiko nächste Woche)
    critical_orders = db.query(PurchaseOrder, Supplier).join(Supplier).filter(
        (PurchaseOrder.planned_delivery_date < today) |
        (and_(
            PurchaseOrder.planned_delivery_date.between(today, next_week),
            PurchaseOrder.current_status == "ordered"
        ))
    ).order_by(PurchaseOrder.planned_delivery_date.asc()).limit(30).all()
    
    critical_list = []
    for order, supplier in critical_orders:
        delay = (today - order.planned_delivery_date).days if order.planned_delivery_date < today else 0
        critical_list.append(
            CriticalOrderItem(
                order_id=order.id,
                order_number=order.order_number,
                supplier=supplier.name,
                planned_date=order.planned_delivery_date.isoformat(),
                status=order.current_status,
                delay_days=max(0, delay)
            )
        )
    
    return DashboardResponse(
        kpis=DashboardKPIs(
            due_today=due_today,
            overdue=overdue,
            at_risk_next_week=at_risk,
            estimated_daily_loss_euro=estimated_loss
        ),
        critical_order_list=critical_list
    )