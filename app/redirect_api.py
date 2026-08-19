from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.repository import get_short_url, record_click

router = APIRouter(tags=["redirect"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/r/{code}", include_in_schema=False)
def redirect_short_url(code: str, request: Request, db: Session = Depends(get_db)):
    item = get_short_url(db, code)
    if not item:
        raise HTTPException(status_code=404, detail="short URL not found")
    record_click(db, item, request.headers.get("user-agent"), request.headers.get("referer"))
    return RedirectResponse(item.target_url, status_code=307)
