from __future__ import annotations

import uuid
from pathlib import Path

from ..config import settings


async def store_pdf(content: bytes, filename: str, folder: str) -> str:
    if settings.supabase_url and settings.supabase_key:
        return await _store_supabase(content, filename, folder)
    return _store_local(content, filename, folder)


async def _store_supabase(content: bytes, filename: str, folder: str) -> str:
    from supabase import create_client

    client = create_client(settings.supabase_url, settings.supabase_key)
    storage_path = f"{folder}/{uuid.uuid4()}_{filename}"
    client.storage.from_(settings.supabase_storage_bucket).upload(
        storage_path,
        content,
        {"content-type": "application/pdf"},
    )
    return storage_path


def _store_local(content: bytes, filename: str, folder: str) -> str:
    base = Path(settings.local_storage_path) / folder
    base.mkdir(parents=True, exist_ok=True)
    storage_path = f"{folder}/{uuid.uuid4()}_{filename}"
    full_path = Path(settings.local_storage_path) / storage_path
    full_path.write_bytes(content)
    return storage_path
