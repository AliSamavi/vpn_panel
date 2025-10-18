from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from datetime import datetime, timedelta
from .servers import create_server, update_server, delete_server
from .configs import add_config, delete_config

# Import API functions and security tools
from .auth import login as api_login, LoginIn
from .servers import create_server, update_server
from .configs import add_config, delete_config
from .notifications import send_push, delete_notification as api_delete_notification
from app.utils.security import decode_jwt

router = APIRouter(tags=["Web"])
templates = Jinja2Templates(directory="templates")

async def get_admin_from_cookie(request: Request):
    token_cookie = request.cookies.get("access_token")
    if not token_cookie:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        scheme, token = token_cookie.split()
        if scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Invalid authentication scheme")

        payload = decode_jwt(token)
        username = payload.get("sub")
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except Exception:
        raise HTTPException(status_code=401, detail="Could not validate credentials")

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.post("/login", response_class=HTMLResponse)
def handle_login(request: Request, db: Session = Depends(get_db), username: str = Form(...), password: str = Form(...)):
    try:
        login_payload = LoginIn(username=username, password=password)
        token_data = api_login(login_payload, db)
        token = token_data["access_token"]
        response = RedirectResponse(url="/admin", status_code=303)
        response.set_cookie(key="access_token", value=f"Bearer {token}", httponly=True)
        return response
    except Exception:
        return templates.TemplateResponse("login.html", {"request": request, "error": "نام کاربری یا رمز عبور اشتباه است."})

@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    if not request.cookies.get("access_token"):
        return RedirectResponse(url="/admin/login", status_code=303)

    servers = db.query(models.Server).all()
    threshold = datetime.utcnow() - timedelta(minutes=5)
    active_users = db.query(models.User).filter(models.User.last_seen >= threshold).count()
    return templates.TemplateResponse("dashboard.html", {
        "request": request, "username": "ادمین", "servers": servers,
        "server_count": len(servers), "active_users": active_users
    })

@router.get("/logout")
def logout():
    response = RedirectResponse(url="/admin/login", status_code=303)
    response.delete_cookie("access_token")
    return response

@router.get("/add-server", response_class=HTMLResponse)
def add_server_page(request: Request, admin: str = Depends(get_admin_from_cookie)):
    return templates.TemplateResponse("add_server.html", {"request": request})

@router.post("/add-server")
def handle_add_server(
    db: Session = Depends(get_db),
    admin: str = Depends(get_admin_from_cookie),
    name: str = Form(...), ip: str = Form(...),
    country: str = Form(None), location: str = Form(None)
):
    server_data = schemas.ServerCreate(name=name, ip=ip, country=country, location=location)
    create_server(server=server_data, db=db, admin=admin)
    return RedirectResponse(url="/admin", status_code=303)

@router.get("/server/{server_id}/add-config", response_class=HTMLResponse)
def add_config_page(request: Request, server_id: int, db: Session = Depends(get_db), admin: str = Depends(get_admin_from_cookie)):
    server = db.query(models.Server).filter(models.Server.id == server_id).first()
    return templates.TemplateResponse("add_config.html", {"request": request, "server_id": server_id, "server_name": server.name})

@router.post("/server/{server_id}/add-config")
def handle_add_config(
    request: Request, # Add request to pass to the template on error
    server_id: int,
    db: Session = Depends(get_db),
    admin: str = Depends(get_admin_from_cookie),
    type: str = Form(...),
    config_text: str = Form(...)
):
    try:
        config_data = schemas.ConfigBase(type=type, config_text=config_text)
        add_config(server_id=server_id, cfg=config_data, db=db, admin=admin)
        return RedirectResponse(url=f"/admin/server/{server_id}", status_code=303)
    except HTTPException as e:
        server = db.query(models.Server).filter(models.Server.id == server_id).first()
        return templates.TemplateResponse("add_config.html", {
            "request": request,
            "server_id": server_id,
            "server_name": server.name,
            "error": e.detail  # Pass the error message to the template
        })

@router.get("/send-notification", response_class=HTMLResponse)
def send_notification_page(request: Request, db: Session = Depends(get_db), admin: str = Depends(get_admin_from_cookie)):
    notifications = db.query(models.Notification).order_by(models.Notification.created_at.desc()).all()
    return templates.TemplateResponse("send_notification.html", {"request": request, "notifications": notifications})

@router.post("/send-notification")
def handle_send_notification(
    db: Session = Depends(get_db),
    admin: str = Depends(get_admin_from_cookie),
    title: str = Form(...), message: str = Form(...),
    target_country: str = Form(None)
):
    notif_data = schemas.NotificationCreate(title=title, message=message, target_country=target_country)
    send_push(payload=notif_data, db=db, admin=admin)
    return RedirectResponse(url="/admin/send-notification", status_code=303)


@router.get("/server/{server_id}", response_class=HTMLResponse)
def get_server_detail(request: Request, server_id: int, db: Session = Depends(get_db), admin: str = Depends(get_admin_from_cookie)):
    server = db.query(models.Server).filter(models.Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    configs = server.configs
    return templates.TemplateResponse("server_detail.html", {"request": request, "server": server, "configs": configs})

@router.post("/server/{server_id}/update")
def handle_update_server(
    server_id: int, db: Session = Depends(get_db),
    admin: str = Depends(get_admin_from_cookie),
    name: str = Form(...), ip: str = Form(...),
    country: str = Form(None), location: str = Form(None),
    is_active: bool = Form(...)
):
    server_data = schemas.ServerCreate(name=name, ip=ip, country=country, location=location, is_active=is_active)
    update_server(server_id=server_id, server=server_data, db=db, admin=admin)
    return RedirectResponse(url=f"/admin/server/{server_id}", status_code=303)

@router.post("/config/{config_id}/delete")
def handle_delete_config(config_id: int, db: Session = Depends(get_db), admin: str = Depends(get_admin_from_cookie)):
    config_to_delete = db.query(models.Config).filter(models.Config.id == config_id).first()
    if not config_to_delete:
        raise HTTPException(status_code=404, detail="Config not found")

    server_id = config_to_delete.server_id
    delete_config(config_id=config_id, db=db, admin=admin)
    return RedirectResponse(url=f"/admin/server/{server_id}", status_code=303)

@router.post("/server/{server_id}/delete")
def handle_delete_server(
    server_id: int,
    db: Session = Depends(get_db),
    admin: str = Depends(get_admin_from_cookie)
):
    delete_server(server_id=server_id, db=db, admin=admin)
    return RedirectResponse(url="/admin", status_code=303)

@router.post("/notification/{notification_id}/delete")
def handle_delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    admin: str = Depends(get_admin_from_cookie)
):
    api_delete_notification(notification_id=notification_id, db=db, admin=admin)
    return RedirectResponse(url="/admin/send-notification", status_code=303)

@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_db), admin: str = Depends(get_admin_from_cookie)):
    settings = db.query(models.Setting).all()
    settings_dict = {s.key: s.value for s in settings}

    saved_methods_str = settings_dict.get("connection_method", "auto")
    methods_list = saved_methods_str.split(',') if saved_methods_str else []

    # NEW: Fetch auto connection priority
    auto_connection_priority = settings_dict.get("auto_connection_priority", "direct_stunnel_first")

    return templates.TemplateResponse("settings.html", {
        "request": request,
        "connection_methods_list": methods_list,
        "auto_connection_priority": auto_connection_priority, # Pass to template
        "instagram_url": settings_dict.get("INSTAGRAM_URL"),
        "twitter_url": settings_dict.get("TWITTER_URL"),
        "telegram_url": settings_dict.get("TELEGRAM_URL"),
        "website_url": settings_dict.get("WEBSITE_URL"),
        "renewal_url": settings_dict.get("RENEWAL_URL"),
        "ibsng_api_url": settings_dict.get("IBSNG_API_URL"),
        "app_version": settings_dict.get("APP_VERSION")
    })

@router.post("/settings")
async def handle_settings_update(
    request: Request,
    db: Session = Depends(get_db),
    admin: str = Depends(get_admin_from_cookie)
):
    form_data = await request.form()

    # Get list of methods from checkboxes
    methods_list = form_data.getlist("connection_method")
    methods_str = ",".join(methods_list)

    # Get auto priority
    auto_priority = form_data.get("auto_connection_priority")

    settings_data = {
        "connection_method": methods_str,
        "auto_connection_priority": auto_priority, # Save priority
        "INSTAGRAM_URL": form_data.get("instagram_url"),
        "TWITTER_URL": form_data.get("twitter_url"),
        "TELEGRAM_URL": form_data.get("telegram_url"),
        "IBSNG_API_URL": form_data.get("ibsng_api_url"),
        "WEBSITE_URL": form_data.get("website_url"),
        "RENEWAL_URL": form_data.get("renewal_url"),
        "APP_VERSION": form_data.get("app_version"),
    }

    for key, value in settings_data.items():
        setting = db.query(models.Setting).filter(models.Setting.key == key).first()
        if not setting:
            setting = models.Setting(key=key, value=value if value is not None else "")
            db.add(setting)
        else:
            setting.value = value if value is not None else ""
    db.commit()

    return RedirectResponse(url="/admin/settings", status_code=303)
