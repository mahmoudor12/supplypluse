from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal

# ---------- SUPPLIER ----------
class SupplierBase(BaseModel):
    name: str
    contact_person: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None

class SupplierCreate(SupplierBase):
    pass

class SupplierResponse(SupplierBase):
    id: int
    performance_rating: float
    average_delay_days: float
    created_at: datetime
    
    class Config:
        from_attributes = True

# ---------- ORDER ----------
class OrderBase(BaseModel):
    supplier_id: int
    order_number: str
    part_description: Optional[str] = None
    quantity: int = 1
    unit_price: Decimal = Decimal(0)
    total_value: Decimal = Decimal(0)
    planned_delivery_date: date

class OrderCreate(OrderBase):
    pass

class OrderUpdateStatus(BaseModel):
    new_status: str  # ordered, shipped, customs, arrived, delayed, completed
    change_reason: Optional[str] = None

class OrderResponse(OrderBase):
    id: int
    confirmed_delivery_date: Optional[date]
    current_status: str
    last_status_update: datetime
    created_at: datetime
    supplier: Optional[SupplierResponse] = None
    
    class Config:
        from_attributes = True

# ---------- DASHBOARD ----------
class DashboardKPIs(BaseModel):
    due_today: int
    overdue: int
    at_risk_next_week: int
    estimated_daily_loss_euro: float

class CriticalOrderItem(BaseModel):
    order_id: int
    order_number: str
    supplier: str
    planned_date: str
    status: str
    delay_days: int

class DashboardResponse(BaseModel):
    kpis: DashboardKPIs
    critical_order_list: List[CriticalOrderItem]