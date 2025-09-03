from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from app.database import get_db
from app.models.models import Contact, Message, MessageContact, DailyStats
from app.schemas.schemas import BatchSendRequest, ContactBatch, StatsResponse
from datetime import datetime, date, timedelta
import random
from typing import List

router = APIRouter(prefix="/api/user", tags=["user"])

DAILY_LIMIT = 1500

@router.get("/random-contacts")
async def get_random_contacts(
    message_id: int,
    user_session: str,
    db: Session = Depends(get_db)
):
    # Check daily limit
    today = date.today()
    today_sent = db.query(func.count(MessageContact.id)).filter(
        func.date(MessageContact.sent_at) == today
    ).scalar()
    
    if today_sent >= DAILY_LIMIT:
        raise HTTPException(status_code=429, detail="Daily limit reached")
    
    # Get message
    message = db.query(Message).filter(
        Message.id == message_id,
        Message.is_active == True
    ).first()
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Get contacts that haven't received any message in the last 24 hours
    # and are not currently being processed by other users
    twenty_four_hours_ago = datetime.utcnow() - timedelta(hours=24)
    
    # Subquery to get contacts that received messages in last 24 hours
    recent_contacts = db.query(MessageContact.contact_id).filter(
        MessageContact.sent_at > twenty_four_hours_ago
    ).subquery()
    
    # Get available contacts (not in recent_contacts)
    available_contacts = db.query(Contact).filter(
        ~Contact.id.in_(db.query(recent_contacts.c.contact_id))
    ).all()
    
    if not available_contacts:
        raise HTTPException(status_code=404, detail="No available contacts")
    
    # Get random 20 contacts (or less if not enough available)
    batch_size = min(20, len(available_contacts), DAILY_LIMIT - today_sent)
    selected_contacts = random.sample(available_contacts, batch_size)
    
    return ContactBatch(contacts=selected_contacts, message=message)

@router.post("/send-batch")
async def send_sms_batch(request: BatchSendRequest, db: Session = Depends(get_db)):
    return await process_batch_send(request, "sms", db)

@router.post("/send-whatsapp")
async def send_whatsapp_batch(request: BatchSendRequest, db: Session = Depends(get_db)):
    return await process_batch_send(request, "whatsapp", db)

async def process_batch_send(request: BatchSendRequest, platform: str, db: Session):
    # Check daily limit
    today = date.today()
    today_sent = db.query(func.count(MessageContact.id)).filter(
        func.date(MessageContact.sent_at) == today
    ).scalar()
    
    if today_sent >= DAILY_LIMIT:
        raise HTTPException(status_code=429, detail="Daily limit reached")
    
    # Get message
    message = db.query(Message).filter(
        Message.id == request.message_id,
        Message.is_active == True
    ).first()
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Get fresh random contacts (same logic as get_random_contacts)
    twenty_four_hours_ago = datetime.utcnow() - timedelta(hours=24)
    recent_contacts = db.query(MessageContact.contact_id).filter(
        MessageContact.sent_at > twenty_four_hours_ago
    ).subquery()
    
    available_contacts = db.query(Contact).filter(
        ~Contact.id.in_(db.query(recent_contacts.c.contact_id))
    ).all()
    
    if not available_contacts:
        raise HTTPException(status_code=404, detail="No available contacts")
    
    # Get batch size
    batch_size = min(20, len(available_contacts), DAILY_LIMIT - today_sent)
    selected_contacts = random.sample(available_contacts, batch_size)
    
    # Record the send for each contact
    message_contacts = []
    for contact in selected_contacts:
        mc = MessageContact(
            contact_id=contact.id,
            message_id=message.id,
            platform=platform,
            user_session=request.user_session,
            status="sent"
        )
        message_contacts.append(mc)
        db.add(mc)
    
    db.commit()
    
    # Update daily stats
    update_daily_stats(db, platform, len(selected_contacts))
    
    # Prepare response with URLs
    contact_data = []
    for contact in selected_contacts:
        if platform == "sms":
            url = f"sms:{contact.phone}?body={message.content}"
        else:  # whatsapp
            url = f"https://wa.me/{contact.phone.replace('+', '')}?text={message.content}"
        
        contact_data.append({
            "id": contact.id,
            "name": contact.name,
            "phone": contact.phone,
            "url": url
        })
    
    return {
        "message": f"Batch prepared for {platform}",
        "contacts": contact_data,
        "message_content": message.content,
        "sent_count": len(selected_contacts)
    }

@router.get("/stats", response_model=StatsResponse)
async def get_user_stats(db: Session = Depends(get_db)):
    today = date.today()
    
    # Get today's counts
    today_total = db.query(func.count(MessageContact.id)).filter(
        func.date(MessageContact.sent_at) == today
    ).scalar()
    
    today_sms = db.query(func.count(MessageContact.id)).filter(
        and_(
            func.date(MessageContact.sent_at) == today,
            MessageContact.platform == "sms"
        )
    ).scalar()
    
    today_whatsapp = db.query(func.count(MessageContact.id)).filter(
        and_(
            func.date(MessageContact.sent_at) == today,
            MessageContact.platform == "whatsapp"
        )
    ).scalar()
    
    return StatsResponse(
        daily_sent=today_total or 0,
        daily_limit=DAILY_LIMIT,
        remaining=DAILY_LIMIT - (today_total or 0),
        sms_count=today_sms or 0,
        whatsapp_count=today_whatsapp or 0
    )

def update_daily_stats(db: Session, platform: str, count: int):
    today = date.today()
    
    # Get or create daily stats
    stats = db.query(DailyStats).filter(
        func.date(DailyStats.date) == today
    ).first()
    
    if not stats:
        stats = DailyStats(
            date=datetime.combine(today, datetime.min.time()),
            sms_count=0,
            whatsapp_count=0,
            total_count=0
        )
        db.add(stats)
    
    if platform == "sms":
        stats.sms_count += count
    else:
        stats.whatsapp_count += count
    
    stats.total_count += count
    db.commit()

@router.get("/messages")
async def get_active_messages(db: Session = Depends(get_db)):
    messages = db.query(Message).filter(Message.is_active == True).all()
    return messages