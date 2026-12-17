import logging

import redis

from app.config import CACHE_ENABLED, CACHE_TTL, REDIS_URL

log = logging.getLogger(__name__)

client = None
if CACHE_ENABLED and REDIS_URL:
    client = redis.Redis.from_url(REDIS_URL, socket_timeout=0.5, socket_connect_timeout=0.5)

enabled = client is not None


def get(key: str) -> bytes | None:
    if client is None:
        return None
    try:
        return client.get(key)
    except redis.RedisError as exc:
        log.warning("Redis GET failed: %s", exc)
        return None


def put(key: str, value: bytes) -> None:
    if client is None:
        return
    try:
        client.set(key, value, ex=CACHE_TTL)
    except redis.RedisError as exc:
        log.warning("Redis SET failed: %s", exc)
