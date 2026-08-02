from functools import lru_cache
from typing import Optional
from supabase import Client, create_client
from app.core.config import settings

@lru_cache(maxsize=1)
def getSupabase() -> Optional[Client]:
    url = settings.supabase_url.strip()
    key = settings.supabase_service_role_key.strip()

    if not url or not key:
        return None

    return create_client(url,key)
