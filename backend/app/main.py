"""Lernsterne Backend — KI-gestützte Mathematikaufgaben für Grundschulkinder."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import aufgaben, fortschritt

app = FastAPI(
    title="Lernsterne API",
    description="KI-generierte Mathematikaufgaben für Grundschulkinder",
    version="1.0.0",
)

_origins = {
    "http://localhost:5173",
    "http://127.0.0.1:5500",
    "https://enesdoudouzi-sys.github.io",
    "https://antona-frontend.onrender.com",
}
_origins.update(
    origin.strip().rstrip("/")
    for origin in os.getenv("EXTRA_ORIGINS", "").split(",")
    if origin.strip()
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(_origins),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(aufgaben.router, prefix="/aufgaben")
app.include_router(fortschritt.router, prefix="/fortschritt")


@app.get("/health")
def health():
    return {"status": "ok", "app": "Lernsterne API", "version": "1.0.0"}
