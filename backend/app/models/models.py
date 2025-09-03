from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class Contact(Base):
    __tablename__ = "contacts"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    sent_messages = relationship("MessageContact", back_populates="contact")

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Relationship
    sent_messages = relationship("MessageContact", back_populates="message")

class MessageContact(Base):
    __tablename__ = "message_contacts"
    
    id = Column(Integer, primary_key=True, index=True)
    contact_id = Column(Integer, ForeignKey("contacts.id"), nullable=False)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    platform = Column(String(20), nullable=False)  # 'sms' or 'whatsapp'
    status = Column(String(20), default="sent")
    sent_at = Column(DateTime, default=datetime.utcnow)
    user_session = Column(String(100))  # To track which user sent it
    
    # Relationships
    contact = relationship("Contact", back_populates="sent_messages")
    message = relationship("Message", back_populates="sent_messages")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_contact_sent_at', 'contact_id', 'sent_at'),
        Index('idx_platform_sent_at', 'platform', 'sent_at'),
    )

class DailyStats(Base):
    __tablename__ = "daily_stats"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, index=True)
    sms_count = Column(Integer, default=0)
    whatsapp_count = Column(Integer, default=0)
    total_count = Column(Integer, default=0)
    
    __table_args__ = (
        Index('idx_date', 'date'),
    )