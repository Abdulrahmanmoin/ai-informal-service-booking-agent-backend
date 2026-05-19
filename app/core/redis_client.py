import redis
from app.core.config import settings

REDIS_URL = settings.REDIS_URL

# Decode responses ensures we get standard Python strings back, not byte-strings
redis_db = redis.from_url(REDIS_URL, decode_responses=True)