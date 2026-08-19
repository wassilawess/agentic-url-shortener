from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.config import settings
from app.db import SessionLocal
from app.repository import analytics, create_short_url, get_short_url
from app.schemas import AnalyticsResponse, ShortenRequest, ShortenResponse

router = APIRouter(prefix="/api/v1", tags=["url-shortener"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/shorten", response_model=ShortenResponse, status_code=status.HTTP_201_CREATED)
def shorten(payload: ShortenRequest, db: Session = Depends(get_db)):
    try:
        item = create_short_url(db, str(payload.url), payload.custom_alias, settings.short_code_length)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return ShortenResponse(code=item.code, short_url=f"{settings.base_url}/r/{item.code}", target_url=item.target_url, created_at=item.created_at)


@router.get("/urls/{code}/analytics", response_model=AnalyticsResponse)
def url_analytics(code: str, db: Session = Depends(get_db)):
    item = get_short_url(db, code)
    if not item:
        raise HTTPException(status_code=404, detail="short URL not found")
    total, first, last = analytics(db, item)
    return AnalyticsResponse(code=item.code, target_url=item.target_url, total_clicks=total, first_clicked_at=first, last_clicked_at=last)


@router.get("/urls/{code}")
def get_url(code: str, db: Session = Depends(get_db)):
    item = get_short_url(db, code)
    if not item:
        raise HTTPException(status_code=404, detail="short URL not found")
    return {"code": item.code, "target_url": item.target_url, "created_at": item.created_at}

