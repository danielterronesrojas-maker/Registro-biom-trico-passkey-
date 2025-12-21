from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine

from app.api import users, auth_webauthn, qr

settings = get_settings()

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.PROJECT_NAME, version="0.1.0")

origins = [
    "http://localhost:5173","https://ca81a247d4f9.ngrok-free.app" 
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    print("Database tables created.")

@app.get("/health")
def health_check():
    return {"status": "ok"}

app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(auth_webauthn.router, prefix="/auth/webauthn", tags=["webauthn"])
app.include_router(qr.router, prefix="/qr", tags=["qr"])