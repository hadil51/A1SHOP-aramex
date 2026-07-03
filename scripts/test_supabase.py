"""Quick Supabase connectivity check."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / "backend" / ".env")

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")

print("URL:", url)
print("Key prefix:", (key or "")[:20], "...")

try:
    from supabase import create_client

    client = create_client(url, key)
    buckets = client.storage.list_buckets()
    print("Storage buckets:", [b.name for b in buckets])
except Exception as exc:
    print("ERROR:", exc)
