from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app import models, schemas
from app.database import get_db
from app.deps import get_current_admin

router = APIRouter(prefix="", tags=["Configs"])

@router.get("/configs/server/{server_id}", response_model=List[schemas.ConfigOut])
def get_configs_for_server(server_id: int, db: Session = Depends(get_db)):
    confs = db.query(models.Config).filter(models.Config.server_id == server_id).all()
    return confs

@router.post("/configs/server/{server_id}", response_model=dict)
def add_config(server_id: int, cfg: schemas.ConfigBase, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    if cfg.type not in ["openvpn_direct", "openvpn_stunnel", "v2ray"]:
        raise HTTPException(status_code=400, detail="Invalid config type")

    existing_config = db.query(models.Config).filter(
        models.Config.server_id == server_id,
        models.Config.type == cfg.type
    ).first()

    if existing_config:
        raise HTTPException(status_code=400, detail=f"پیکربندی از نوع {cfg.type} از قبل برای این سرور وجود دارد.")

    new_conf = models.Config(server_id=server_id, type=cfg.type, config_text=cfg.config_text)
    db.add(new_conf)
    db.commit()
    db.refresh(new_conf)
    return {"message": "Config added", "id": new_conf.id}

@router.put("/configs/{config_id}", response_model=dict)
def update_config(config_id: int, cfg: schemas.ConfigBase, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    conf = db.query(models.Config).filter(models.Config.id == config_id).first()
    if not conf:
        raise HTTPException(status_code=404, detail="Config not found")
    conf.type = cfg.type
    conf.config_text = cfg.config_text
    db.commit()
    return {"message": "Config updated"}

@router.delete("/configs/{config_id}", response_model=dict)
def delete_config(config_id: int, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    conf = db.query(models.Config).filter(models.Config.id == config_id).first()
    if not conf:
        raise HTTPException(status_code=404, detail="Config not found")
    db.delete(conf)
    db.commit()
    return {"message": "Config deleted"}
