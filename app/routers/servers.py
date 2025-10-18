from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app import models, schemas
from app.database import get_db
from app.deps import get_current_admin

router = APIRouter(prefix="", tags=["Servers"])

@router.get("/servers", response_model=List[schemas.ServerOut])
def list_servers(db: Session = Depends(get_db)):
    servers = db.query(models.Server).all()
    return servers

@router.post("/servers", response_model=dict)
def create_server(server: schemas.ServerCreate, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    new_server = models.Server(
        name=server.name,
        ip=server.ip,
        country=server.country,
        location=server.location,
        is_active=server.is_active
    )
    db.add(new_server)
    db.commit()
    db.refresh(new_server)
    return {"message": "Server created", "id": new_server.id}

@router.put("/servers/{server_id}", response_model=dict)
def update_server(server_id: int, server: schemas.ServerCreate, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    s = db.query(models.Server).filter(models.Server.id == server_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Server not found")
    s.name = server.name
    s.ip = server.ip
    s.country = server.country
    s.location = server.location
    s.is_active = server.is_active
    db.commit()
    return {"message": "Server updated"}

@router.delete("/servers/{server_id}", response_model=dict)
def delete_server(server_id: int, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    s = db.query(models.Server).filter(models.Server.id == server_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Server not found")
    db.delete(s)
    db.commit()
    return {"message": "Server deleted"}
