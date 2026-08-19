import secrets
import string
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import ClickEvent, ShortURL


ALPHABET = string.ascii_letters + string.digits


def generate_code(length: int = 7) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def create_short_url(db: Session, target_url: str, custom_alias: str | None, length: int) -> ShortURL:
    code = custom_alias or generate_code(length)
    if db.scalar(select(ShortURL).where(ShortURL.code == code)):
        raise ValueError("short code already exists")
    item = ShortURL(code=code, target_url=target_url, custom_alias=custom_alias is not None)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_short_url(db: Session, code: str) -> ShortURL | None:
    return db.scalar(select(ShortURL).where(ShortURL.code == code))


def record_click(db: Session, item: ShortURL, user_agent: str | None, referrer: str | None) -> None:
    item.click_count += 1
    db.add(ClickEvent(short_url_id=item.id, user_agent=user_agent, referrer=referrer))
    db.commit()


def analytics(db: Session, item: ShortURL) -> tuple[int, datetime | None, datetime | None]:
    clicks = list(db.scalars(select(ClickEvent).where(ClickEvent.short_url_id == item.id).order_by(ClickEvent.clicked_at)))
    return len(clicks), clicks[0].clicked_at if clicks else None, clicks[-1].clicked_at if clicks else None
