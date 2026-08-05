from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, Boolean, ForeignKey, DECIMAL, func
from sqlalchemy.orm import relationship
from app.database import Base
from datetime import datetime

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(100))
    role = Column(String(20), default="manager")

class Supplier(Base):
    __tablename__ = "suppliers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    contact_person = Column(String(100))
    contact_email = Column(String(255))
    contact_phone = Column(String(30))
    performance_rating = Column(Float, default=100.0)
    average_delay_days = Column(Float, default=0.0)
    created_at = Column(DateTime, default=func.now())
    
    # Beziehung zu Bestellungen
    orders = relationship("PurchaseOrder", back_populates="supplier", cascade="all, delete-orphan")

class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"))
    order_number = Column(String(100), unique=True, nullable=False)
    part_description = Column(Text)
    quantity = Column(Integer, default=1)
    unit_price = Column(DECIMAL(10,2))
    total_value = Column(DECIMAL(12,2))
    planned_delivery_date = Column(Date, nullable=False)
    confirmed_delivery_date = Column(Date, nullable=True)
    current_status = Column(String(30), default="ordered")  # ordered, shipped, customs, arrived, delayed, completed
    last_status_update = Column(DateTime, default=func.now(), onupdate=func.now())
    created_at = Column(DateTime, default=func.now())
    
    supplier = relationship("Supplier", back_populates="orders")
    history = relationship("OrderStatusHistory", back_populates="order", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="order", cascade="all, delete-orphan")

class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("purchase_orders.id", ondelete="CASCADE"))
    status = Column(String(30))
    changed_at = Column(DateTime, default=func.now())
    change_reason = Column(Text)
    
    order = relationship("PurchaseOrder", back_populates="history")

class IncomingEmail(Base):
    __tablename__ = "incoming_emails"
    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True)
    subject = Column(String(255))
    body = Column(Text)
    parsed_eta = Column(Date, nullable=True)
    matched_order_number = Column(String(100), nullable=True)
    is_processed = Column(Boolean, default=False)
    received_at = Column(DateTime, default=func.now())

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("purchase_orders.id", ondelete="CASCADE"))
    alert_type = Column(String(50))  # overdue, critical_today, status_stagnant
    message = Column(Text)
    is_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    
    order = relationship("PurchaseOrder", back_populates="alerts")