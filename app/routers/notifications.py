from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app import models, schemas
from app.database import get_db
from app.utils.firebase import send_notification
from app.deps import get_current_admin
from typing import List
from datetime import datetime

router = APIRouter(prefix="/notifications", tags=["Notifications"])

@router.post("/send")
def send_push(payload: schemas.NotificationCreate, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    notif = models.Notification(title=payload.title, message=payload.message, target_country=payload.target_country)
    db.add(notif)
    db.commit()
    # determine topic
    topic = f"country_{payload.target_country}" if payload.target_country else "all"
    try:
        response = send_notification(payload.title, payload.message, topic=topic)
    except Exception as e:
        # if firebase not configured, return informational message
        return {"message": "Saved notification to DB, firebase send failed", "error": str(e)}
    return {"message": "Notification sent", "firebase_response": response}

@router.get("", response_model=List[schemas.NotificationOut])
def get_notifications(db: Session = Depends(get_db)):
    return db.query(models.Notification).all()

@router.get("/since/{iso_date}", response_model=List[schemas.NotificationOut])
def get_notifications_since(iso_date: str, db: Session = Depends(get_db)):
    try:
        date = datetime.fromisoformat(iso_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ISO 8601 date format")
    return db.query(models.Notification).filter(models.Notification.created_at > date).all()

@router.delete("/{notification_id}", response_model=dict)
def delete_notification(notification_id: int, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    notif = db.query(models.Notification).filter(models.Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    db.delete(notif)
    db.commit()
    return {"message": "Notification deleted"}
