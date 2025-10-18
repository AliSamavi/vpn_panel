from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
import httpx
import json
from app import models, schemas
from app.database import get_db
from datetime import datetime
from typing import Optional

router = APIRouter(prefix="/radius", tags=["RADIUS"])

class LoginRequest(BaseModel):
    username: str
    password: str
    device_id: str
    country: Optional[str] = None
    app_version: Optional[str] = None

@router.post("/login")
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    setting = db.query(models.Setting).filter(models.Setting.key == "IBSNG_API_URL").first()

    if not setting or not setting.value:
        raise HTTPException(
            status_code=501,
            detail="IBSng authentication is not configured on the server."
        )

    user = db.query(models.User).filter(models.User.device_id == request.device_id).first()
    if user:
        user.last_seen = datetime.utcnow()
    else:
        user = models.User(device_id=request.device_id, country=request.country)
        db.add(user)
    db.commit()

    settings = db.query(models.Setting).all()
    settings_dict = {s.key: s.value for s in settings}

    connection_method_str = settings_dict.get("connection_method", "auto")
    methods_list = connection_method_str.split(',') if connection_method_str else []

    if "auto" in methods_list:
        auto_priority = settings_dict.get("auto_connection_priority", "direct_stunnel_first")
        other_methods = [m for m in methods_list if m != 'auto']

        if auto_priority == "v2ray_first":
            sorted_methods = sorted(other_methods, key=lambda x: x != 'v2ray')
        else:
            sorted_methods = sorted(other_methods, key=lambda x: x not in ['direct', 'stunnel'])

        connection_methods_response = ['auto'] + sorted_methods
    else:
        connection_methods_response = methods_list

    app_version_setting = db.query(models.Setting).filter(models.Setting.key == "APP_VERSION").first()
    requires_update = app_version_setting and request.app_version != app_version_setting.value

    social_links_keys = ["INSTAGRAM_URL", "TWITTER_URL", "TELEGRAM_URL", "WEBSITE_URL", "RENEWAL_URL"]
    social_links_query = db.query(models.Setting).filter(models.Setting.key.in_(social_links_keys)).all()
    social_links = {key.replace("_URL", "").lower(): None for key in social_links_keys}
    for link in social_links_query:
        social_links[link.key.replace("_URL", "").lower()] = link.value or None

    api_url = setting.value
    full_url = f"{api_url}/IBSng/api.php?user={request.username}&pass={request.password}"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(full_url, timeout=10)
            response.raise_for_status()

            ibsng_response = response.json()
            ibsng_response["social_links"] = social_links
            ibsng_response["connection_methods"] = connection_methods_response
            ibsng_response["requires_update"] = requires_update

            return {"success": True, "response": ibsng_response}

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Connection to IBSng server timed out.")
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while communicating with the IBSng server: {e}"
        )
