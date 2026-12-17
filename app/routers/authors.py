from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Author, Post
from app.schemas import AuthorIn, AuthorOut, PostOut

router = APIRouter(prefix="/authors", tags=["authors"])


def _get_or_404(db: Session, author_id: int) -> Author:
    author = db.get(Author, author_id)
    if author is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Author not found")
    return author


@router.get("", response_model=list[AuthorOut])
def list_authors(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[Author]:
    return list(db.scalars(select(Author).order_by(Author.id).limit(limit).offset(offset)))


@router.get("/{author_id}", response_model=AuthorOut)
def get_author(author_id: int, db: Session = Depends(get_db)) -> Author:
    return _get_or_404(db, author_id)


@router.get("/{author_id}/posts", response_model=list[PostOut])
def author_posts(author_id: int, db: Session = Depends(get_db)) -> list[Post]:
    _get_or_404(db, author_id)
    return list(db.scalars(select(Post).where(Post.author_id == author_id).order_by(Post.created_at.desc())))


@router.post("", response_model=AuthorOut, status_code=status.HTTP_201_CREATED)
def create_author(data: AuthorIn, db: Session = Depends(get_db)) -> Author:
    author = Author(**data.model_dump())
    db.add(author)
    db.commit()
    return author


@router.put("/{author_id}", response_model=AuthorOut)
def update_author(author_id: int, data: AuthorIn, db: Session = Depends(get_db)) -> Author:
    author = _get_or_404(db, author_id)
    author.name = data.name
    author.bio = data.bio
    db.commit()
    return author


@router.delete("/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_author(author_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(_get_or_404(db, author_id))
    db.commit()
