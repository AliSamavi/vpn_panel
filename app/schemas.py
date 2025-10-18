from pydantic import BaseModel, field_validator
from typing import List, Optional, Dict
from datetime import datetime

class ConfigBase(BaseModel):
    type: str
    config_text: str

class ConfigOut(ConfigBase):
    id: int
    updated_at: Optional[datetime]

    class Config:
        orm_mode = True

class ServerBase(BaseModel):
    name: str
    ip: str
    country: Optional[str]
    location: Optional[str]
    is_active: Optional[bool] = True

class ServerCreate(ServerBase):
    pass

class ServerOut(ServerBase):
    id: int
    created_at: Optional[datetime]
    configs: Dict[str, ConfigOut] = {}

    @field_validator('configs', mode='before')
    def configs_to_dict(cls, v):
        if isinstance(v, list):
            return {config.type: config for config in v}
        return v

    class Config:
        orm_mode = True

class UserReport(BaseModel):
    device_id: str
    country: Optional[str]

class ActiveUsersOut(BaseModel):
    active_users: int

class NotificationCreate(BaseModel):
    title: str
    message: str
    target_country: Optional[str] = None

class NotificationOut(NotificationCreate):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True
