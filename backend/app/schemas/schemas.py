from pydantic import BaseModel, validator
from datetime import datetime
from typing import List, Optional
import re

class ContactBase(BaseModel):
    name: str
    phone: str
    
    @validator('phone')
    def validate_phone(cls, v):
        # Clean phone number
        phone = re.sub(r'[^\d+]', '', v)
        if not phone:
            raise ValueError('Phone number is required')
        return phone

class ContactCreate(ContactBase):
    pass

class Contact(ContactBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class MessageBase(BaseModel):
    title: str
    content: str

class MessageCreate(MessageBase):
    pass

class MessageUpdate(MessageBase):
    is_active: Optional[bool] = None

class Message(MessageBase):
    id: int
    created_at: datetime
    updated_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True

class BatchSendRequest(BaseModel):
    message_id: int
    platform: str
    user_session: str
    
    @validator('platform')
    def validate_platform(cls, v):
        if v not in ['sms', 'whatsapp']:
            raise ValueError('Platform must be sms or whatsapp')
        return v

class ContactBatch(BaseModel):
    contacts: List[Contact]
    message: Message

class StatsResponse(BaseModel):
    daily_sent: int
    daily_limit: int
    remaining: int
    sms_count: int
    whatsapp_count: int

class AdminAuth(BaseModel):
    password: str

class SearchResponse(BaseModel):
    contacts: List[Contact]
    total: int