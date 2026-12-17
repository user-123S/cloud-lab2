from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import cache
from app.db import get_db
from app.models import Author, Post
from app.schemas import PostIn, PostOut, PostUpdate

router = APIRouter(prefix="/posts", tags=["posts"])
post_list = TypeAdapter(list[PostOut])


def _get_or_404(db: Session, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    return post


@router.get("", response_model=list[PostOut])
def list_posts(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> Response:
    key = f"posts:list:{limit}:{offset}"
    cached = cache.get(key)
    if cached is not None:
        return Response(cached, media_type="application/json", headers={"X-Cache": "HIT"})

    stmt = select(Post).order_by(Post.created_at.desc(), Post.id.desc()).limit(limit).offset(offset)
    body = post_list.dump_json(post_list.validate_python(db.scalars(stmt).all(), from_attributes=True))
    cache.put(key, body)
    headers = {"X-Cache": "MISS"} if cache.enabled else {}
    return Response(body, media_type="application/json", headers=headers)


@router.get("/{post_id}", response_model=PostOut)
def get_post(post_id: int, db: Session = Depends(get_db)) -> Post:
    return _get_or_404(db, post_id)


@router.post("", response_model=PostOut, status_code=status.HTTP_201_CREATED)
def create_post(data: PostIn, db: Session = Depends(get_db)) -> Post:
    if db.get(Author, data.author_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Author does not exist")
    post = Post(**data.model_dump())
    db.add(post)
    db.commit()
    return post


@router.patch("/{post_id}", response_model=PostOut)
def update_post(post_id: int, data: PostUpdate, db: Session = Depends(get_db)) -> Post:
    post = _get_or_404(db, post_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(post, field, value)
    db.commit()
    return post


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(post_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(_get_or_404(db, post_id))
    db.commit()
