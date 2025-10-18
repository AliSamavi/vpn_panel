from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.utils.security import decode_jwt

security = HTTPBearer()

def get_current_admin(creds: HTTPAuthorizationCredentials = Depends(security)):
    token = creds.credentials
    payload = decode_jwt(token)
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="Invalid token")
    return username
