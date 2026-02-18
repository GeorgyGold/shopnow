import os
import redis

r = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)

def cache_get(key: str):
    return r.get(key)

def cache_set(key: str, value: str, ttl: int):
    r.setex(key, ttl, value)

def cache_incr(key: str) -> int:
    return int(r.incr(key))
