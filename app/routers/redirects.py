from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app import models

router = APIRouter()

def get_social_link(key: str, db: Session):
    setting = db.query(models.Setting).filter(models.Setting.key == key).first()
    return setting.value if setting and setting.value else "https://example.com"


@router.get("/instagram")
def redirect_instagram(db: Session = Depends(get_db)):
    url = get_social_link("INSTAGRAM_URL", db)
    return RedirectResponse(url=url)

@router.get("/twitter")
def redirect_twitter(db: Session = Depends(get_db)):
    url = get_social_link("TWITTER_URL", db)
    return RedirectResponse(url=url)

@router.get("/telegram")
def redirect_telegram(db: Session = Depends(get_db)):
    url = get_social_link("TELEGRAM_URL", db)
    return RedirectResponse(url=url)

@router.get("/website")
def redirect_website(db: Session = Depends(get_db)):
    url = get_social_link("WEBSITE_URL", db)
    return RedirectResponse(url=url)

@router.get("/renewal")
def redirect_renewal(db: Session = Depends(get_db)):
    url = get_social_link("RENEWAL_URL", db)
    return RedirectResponse(url=url)
