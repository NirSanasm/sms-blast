from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from decouple import config
import os

DATABASE_URL = config('DATABASE_URL', default='postgresql://postgres:password@localhost/broadcast_app')

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()