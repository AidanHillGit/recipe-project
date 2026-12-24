from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import Tag, User
from app.schemas import TagRead

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=list[TagRead])
def list_tags(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Return the logged-in user's tags, in alphabetical order."""
    query = select(Tag).where(Tag.owner_id == current_user.id).order_by(Tag.name)

    tags = db.scalars(query).all()
    return tags
