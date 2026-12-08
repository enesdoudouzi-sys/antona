import os
from urllib.parse import urlsplit

from fastapi import HTTPException


def get_supabase_url() -> str:
    value = os.environ.get("SUPABASE_URL", "").strip()
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        _ = parsed.port
    except ValueError:
        raise HTTPException(503, "Supabase ist für geschützte Daten nicht sicher konfiguriert.") from None

    local_hosts = {"localhost", "127.0.0.1", "::1"}
    if (
        not hostname
        or parsed.scheme not in {"https", "http"}
        or (parsed.scheme != "https" and hostname not in local_hosts)
        or parsed.username
        or parsed.password
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise HTTPException(503, "Supabase ist für geschützte Daten nicht sicher konfiguriert.")

    return f"{parsed.scheme}://{parsed.netloc}"
