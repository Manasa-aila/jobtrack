from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

# In-memory storage is per-process; use a Redis storage_uri if the API scales out.
limiter = Limiter(key_func=get_remote_address, enabled=settings.rate_limit_enabled)
