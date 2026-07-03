from __future__ import annotations

import logging

from ..config import settings

logger = logging.getLogger(__name__)


def ensure_storage_bucket() -> None:
    if not settings.supabase_url or not settings.supabase_key:
        return
    try:
        from supabase import create_client

        client = create_client(settings.supabase_url, settings.supabase_key)
        buckets = client.storage.list_buckets()
        names = {b.name for b in buckets}
        if settings.supabase_storage_bucket not in names:
            client.storage.create_bucket(
                settings.supabase_storage_bucket,
                options={"public": False},
            )
            logger.info("Created Supabase storage bucket: %s", settings.supabase_storage_bucket)
        else:
            logger.info("Supabase storage bucket ready: %s", settings.supabase_storage_bucket)
    except Exception as exc:
        logger.warning("Supabase storage init skipped: %s", exc)
