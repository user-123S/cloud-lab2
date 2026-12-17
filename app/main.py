import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models
from app.config import APP_VERSION
from app.db import Base, engine, get_db
from app.routers import authors, posts

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Blog API", version=APP_VERSION, lifespan=lifespan)


@app.get("/")
def root() -> dict:
    return {"service": "blog-api", "version": APP_VERSION}


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/stats/db")
def db_stats(db: Session = Depends(get_db)) -> dict:
    _, value = db.execute(text("SHOW GLOBAL STATUS LIKE 'Com_select'")).one()
    return {"com_select": int(value)}


app.include_router(authors.router)
app.include_router(posts.router)
