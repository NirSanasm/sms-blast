from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.models import Contact, Message, MessageContact
from app.schemas.schemas import ContactCreate, Contact as ContactSchema, MessageCreate, MessageUpdate, Message as MessageSchema, AdminAuth
from app.utils.auth import verify_admin_password, create_access_token
import pandas as pd
import io
from typing import List

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.post("/auth")
async def admin_login(auth_data: AdminAuth):
    if not verify_admin_password(auth_data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin password"
        )
    
    access_token = create_access_token(data={"sub": "admin"})
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/upload")
async def upload_contacts(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    try:
        contents = await file.read()
        df = pd.read_csv(io.StringIO(contents.decode('utf-8')))
        
        # Validate required columns
        if 'Name' not in df.columns or 'Phone' not in df.columns:
            raise HTTPException(status_code=400, detail="CSV must have 'Name' and 'Phone' columns")
        
        contacts_added = 0
        contacts_updated = 0
        
        for _, row in df.iterrows():
            name = str(row['Name']).strip()
            phone = str(row['Phone']).strip()
            
            if not name or not phone or phone == 'nan':
                continue
            
            # Clean phone number
            import re
            phone = re.sub(r'[^\d+]', '', phone)
            
            if not phone:
                continue
            
            # Upsert logic
            existing_contact = db.query(Contact).filter(Contact.phone == phone).first()
            
            if existing_contact:
                existing_contact.name = name
                contacts_updated += 1
            else:
                new_contact = Contact(name=name, phone=phone)
                db.add(new_contact)
                contacts_added += 1
        
        db.commit()
        
        return {
            "message": "Contacts uploaded successfully",
            "added": contacts_added,
            "updated": contacts_updated
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@router.get("/messages", response_model=List[MessageSchema])
async def get_messages(db: Session = Depends(get_db)):
    messages = db.query(Message).filter(Message.is_active == True).all()
    return messages

@router.post("/messages", response_model=MessageSchema)
async def create_message(message: MessageCreate, db: Session = Depends(get_db)):
    db_message = Message(**message.dict())
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    return db_message

@router.put("/messages/{message_id}", response_model=MessageSchema)
async def update_message(message_id: int, message: MessageUpdate, db: Session = Depends(get_db)):
    db_message = db.query(Message).filter(Message.id == message_id).first()
    if not db_message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    for field, value in message.dict(exclude_unset=True).items():
        setattr(db_message, field, value)
    
    db.commit()
    db.refresh(db_message)
    return db_message

@router.delete("/messages/{message_id}")
async def delete_message(message_id: int, db: Session = Depends(get_db)):
    db_message = db.query(Message).filter(Message.id == message_id).first()
    if not db_message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    db_message.is_active = False
    db.commit()
    return {"message": "Message deleted successfully"}

@router.get("/stats")
async def get_admin_stats(db: Session = Depends(get_db)):
    total_contacts = db.query(func.count(Contact.id)).scalar()
    total_messages = db.query(func.count(Message.id)).filter(Message.is_active == True).scalar()
    
    # Today's stats
    from datetime import datetime, date
    today = date.today()
    today_sent = db.query(func.count(MessageContact.id)).filter(
        func.date(MessageContact.sent_at) == today
    ).scalar()
    
    return {
        "total_contacts": total_contacts,
        "total_messages": total_messages,
        "today_sent": today_sent
    }

@router.get("/template")
async def download_template():
    from fastapi.responses import StreamingResponse
    import csv
    import io
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Name', 'Phone'])
    writer.writerow(['John Doe', '+1234567890'])
    writer.writerow(['Jane Smith', '+0987654321'])
    
    response = StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type='text/csv',
        headers={"Content-Disposition": "attachment; filename=contacts_template.csv"}
    )
    return response