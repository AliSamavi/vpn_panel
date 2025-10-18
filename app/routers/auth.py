from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app import models
from app.database import get_db
from app.utils.security import verify_password, create_jwt, hash_password
from pydantic import BaseModel

router = APIRouter(prefix="/auth", tags=["Auth"])

class LoginIn(BaseModel):
    username: str
    password: str

@router.post("/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    admin = db.query(models.Admin).filter(models.Admin.username == payload.username).first()
    if not admin or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_jwt({"sub": admin.username})
    return {"access_token": token, "token_type": "bearer"}

# Utility: create initial admin (only for CLI use)
@router.post("/create-admin", include_in_schema=False)
def create_admin(payload: LoginIn, db: Session = Depends(get_db)):
    existing = db.query(models.Admin).filter(models.Admin.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Admin already exists")
    admin = models.Admin(username=payload.username, password_hash=hash_password(payload.password))
    db.add(admin)
    db.commit()
    return {"message": "Admin created"}
