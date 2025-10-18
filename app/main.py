from fastapi import FastAPI, APIRouter
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
from app.routers import auth, servers, configs, stats, notifications, web, redirects, radius

Base.metadata.create_all(bind=engine)

app = FastAPI(title="VPN Admin Panel API (FastAPI + SQLite)")

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(redirects.router)

api_router = APIRouter(prefix="/api")
admin_router = APIRouter(prefix="/admin")

api_router.include_router(auth.router)
api_router.include_router(servers.router)
api_router.include_router(configs.router)
api_router.include_router(stats.router)
api_router.include_router(notifications.router)
api_router.include_router(radius.router)

admin_router.include_router(web.router)

app.include_router(api_router)
app.include_router(admin_router)
