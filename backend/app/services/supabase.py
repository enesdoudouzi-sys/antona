import os
from typing import Any

import httpx
from fastapi import HTTPException

from app.supabase_config import get_supabase_url

_PAGE_SIZE = 1000


def _request(method: str, table: str, *, params=None, json=None) -> Any:
    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not service_key:
        raise HTTPException(503, "Supabase ist für geschützte Daten nicht konfiguriert.")

    try:
        response = httpx.request(
            method,
            f"{get_supabase_url()}/rest/v1/{table}",
            headers={
                "apikey": service_key,
                "Authorization": f"Bearer {service_key}",
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
            params=params,
            json=json,
            timeout=10.0,
        )
    except httpx.RequestError:
        raise HTTPException(503, "Die Datenbank ist nicht erreichbar.") from None

    if not response.is_success:
        raise HTTPException(502, "Die Datenbankanfrage ist fehlgeschlagen.")
    if response.status_code == 204 or not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        raise HTTPException(502, "Die Datenbank hat eine ungültige Antwort geliefert.") from None


def save_progress(user_id: str, profile_name: str, entry: dict) -> None:
    _request(
        "POST",
        "progress_entries",
        json=[{"user_id": user_id, "profile_name": profile_name, **entry}],
    )


def load_progress(user_id: str, profile_name: str) -> list[dict]:
    return _load_rows(
        "progress_entries",
        user_id,
        profile_name,
        "profile_name,theme,correct,points,difficulty",
        "created_at.asc",
    )


def save_adaptive_result(user_id: str, profile_name: str, theme: str, correct: bool) -> None:
    _request(
        "POST",
        "adaptive_performance",
        json=[{
            "user_id": user_id,
            "profile_name": profile_name,
            "theme": theme,
            "correct": correct,
        }],
    )


def load_adaptive_performance(user_id: str, profile_name: str) -> dict[str, list[bool]]:
    performance: dict[str, list[bool]] = {}
    for row in _load_rows(
        "adaptive_performance",
        user_id,
        profile_name,
        "theme,correct,created_at",
        "created_at.desc",
    ):
        theme = row.get("theme")
        correct = row.get("correct")
        if isinstance(theme, str) and isinstance(correct, bool):
            recent = performance.setdefault(theme, [])
            if len(recent) < 10:
                recent.append(correct)
    return performance


def _load_rows(
    table: str,
    user_id: str,
    profile_name: str,
    columns: str,
    order: str,
) -> list[dict]:
    rows = []
    offset = 0
    while True:
        page = _request(
            "GET",
            table,
            params={
                "select": columns,
                "user_id": f"eq.{user_id}",
                "profile_name": f'eq."{_postgrest_quote(profile_name)}"',
                "order": order,
                "limit": str(_PAGE_SIZE),
                "offset": str(offset),
            },
        )
        if not isinstance(page, list):
            raise HTTPException(502, "Die Datenbank hat ungültige Fortschrittsdaten geliefert.")
        rows.extend(page)
        if len(page) < _PAGE_SIZE:
            return rows
        offset += len(page)


def _postgrest_quote(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')
