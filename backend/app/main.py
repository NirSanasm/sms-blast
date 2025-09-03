from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine
from app.models.models import Base
from app.api import admin, user, search

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SMS & WhatsApp Broadcast API",
    description="API for managing SMS and WhatsApp broadcast campaigns",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React app URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(admin.router)
app.include_router(user.router)
app.include_router(search.router)

@app.get("/")
async def root():
    return {"message": "SMS & WhatsApp Broadcast API is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)