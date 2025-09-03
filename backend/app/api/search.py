from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Contact
from app.schemas.schemas import SearchResponse
from typing import Optional

router = APIRouter(prefix="/api/search", tags=["search"])

@router.get("/phone", response_model=SearchResponse)
async def search_phone(
    q: str = Query(..., min_length=1, description="Phone number to search"),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    # Clean search query
    import re
    clean_query = re.sub(r'[^\d+]', '', q)
    
    if not clean_query:
        return SearchResponse(contacts=[], total=0)
    
    # Search contacts with phone containing the query
    contacts = db.query(Contact).filter(
        Contact.phone.contains(clean_query)
    ).limit(limit).all()
    
    total = db.query(Contact).filter(
        Contact.phone.contains(clean_query)
    ).count()
    
    return SearchResponse(contacts=contacts, total=total)