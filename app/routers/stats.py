from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="", tags=["Stats"])

@router.post("/stats/online", response_model=dict)
def report_online(payload: schemas.UserReport, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.device_id == payload.device_id).first()
    if user:
        user.last_seen = datetime.utcnow()
    else:
        user = models.User(device_id=payload.device_id, country=payload.country)
        db.add(user)

    settings = db.query(models.Setting).all()
    settings_dict = {s.key: s.value for s in settings}
    
    connection_method_str = settings_dict.get("connection_method", "auto")
    methods_list = connection_method_str.split(',') if connection_method_str else []

    if "auto" in methods_list:
        auto_priority = settings_dict.get("auto_connection_priority", "direct_stunnel_first")
        other_methods = [m for m in methods_list if m != 'auto']
        
        # Sort based on priority
        if auto_priority == "v2ray_first":
            # Puts 'v2ray' at the beginning, keeps order of others
            sorted_methods = sorted(other_methods, key=lambda x: x != 'v2ray')
        else: # 'direct_stunnel_first' or default
            # Puts 'direct' and 'stunnel' at the beginning
            sorted_methods = sorted(other_methods, key=lambda x: x not in ['direct', 'stunnel'])
        
        # Final list starts with 'auto'
        final_methods = ['auto'] + sorted_methods
    else:
        final_methods = methods_list
    
    db.commit()

    return {"message": "Online status updated", "connection_methods": final_methods}


@router.get("/stats/active-users", response_model=schemas.ActiveUsersOut)
def active_users(db: Session = Depends(get_db)):
    threshold = datetime.utcnow() - timedelta(minutes=5)
    count = db.query(models.User).filter(models.User.last_seen >= threshold).count()
    return {"active_users": count}
