import os
from uuid import UUID

import httpx
from fastapi import Header, HTTPException

from app.supabase_config import get_supabase_url


def get_current_user(authorization: str | None = Header(default=None)) -> str:
    if not authorization:
        raise HTTPException(401, "Anmeldung erforderlich.")
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(401, "Ungültige Anmeldung.")

    anon_key = os.environ.get("SUPABASE_ANON_KEY", "").strip()
    if not anon_key:
        raise HTTPException(503, "Supabase ist für geschützte Daten nicht konfiguriert.")

    try:
        response = httpx.get(
            f"{get_supabase_url()}/auth/v1/user",
            headers={
                "apikey": anon_key,
                "Authorization": f"Bearer {parts[1]}",
            },
            timeout=5.0,
        )
    except httpx.RequestError:
        raise HTTPException(503, "Der Anmeldedienst ist nicht erreichbar.") from None

    if response.status_code in (401, 403):
        raise HTTPException(401, "Ungültige oder abgelaufene Anmeldung.")
    if response.status_code != 200:
        raise HTTPException(503, "Die Anmeldung konnte nicht überprüft werden.")

    try:
        user_id = UUID(response.json()["id"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(503, "Der Anmeldedienst hat eine ungültige Identität geliefert.") from None
    return str(user_id)
