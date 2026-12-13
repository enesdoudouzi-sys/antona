import hmac
import logging
import os
import random
from collections import OrderedDict, deque
from dataclasses import dataclass
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Header, HTTPException

from app.models.aufgabe import (
    AdaptiveAnfrage,
    Aufgabe,
    AufgabeAnfrage,
    AntwortErgebnis,
    AntwortPruefen,
    Schwierigkeit,
)
from app.services.ki_aufgaben import (
    generiere_aufgabe,
    _ERMUTIGUNG_RICHTIG,
    _ERMUTIGUNG_FALSCH,
)

router = APIRouter(tags=["Aufgaben"])
logger = logging.getLogger(__name__)

# Flüchtiger Cache: nur der Server kennt die richtige Antwort. Einträge gelten
# 30 Minuten; eine Antwort darf pro Aufgaben-ID nur einmal festgelegt werden.
@dataclass
class _GespeicherteAntwort:
    richtige_antwort: str
    ablauf: float
    antwort: str | None = None
    ergebnis: AntwortErgebnis | None = None


_ANTWORT_TTL = 30 * 60
_MAX_AUFGABEN = 5000
_antwort_lock = Lock()
_gespeicherte_antworten: OrderedDict[str, _GespeicherteAntwort] = OrderedDict()

# Spaced repetition: thema → liste der letzten Ergebnisse pro Profil
_MAX_PROFILES = 500
_MAX_GENERATIONS_PER_MINUTE = max(1, int(os.getenv("MAX_GENERATION_CALLS_PER_MINUTE", "60")))
_INTERNAL_PROGRESS_TOKEN = os.getenv("INTERNAL_PROGRESS_TOKEN", "")
_generation_events: deque[float] = deque()
_generation_lock = Lock()
_performance_lock = Lock()
_performance: OrderedDict[str, dict[str, list[bool]]] = OrderedDict()


def _check_generation_budget() -> None:
    """Apply a process-wide cost guard before calling the external model."""
    now = monotonic()
    with _generation_lock:
        while _generation_events and now - _generation_events[0] >= 60:
            _generation_events.popleft()
        if len(_generation_events) >= _MAX_GENERATIONS_PER_MINUTE:
            retry_after = max(1, int(60 - (now - _generation_events[0])))
            raise HTTPException(
                status_code=429,
                detail="Zu viele KI-Aufgaben in kurzer Zeit. Bitte gleich erneut versuchen.",
                headers={"Retry-After": str(retry_after)},
            )
        _generation_events.append(now)


def _bereinige_antworten(jetzt: float) -> None:
    abgelaufen = [key for key, wert in _gespeicherte_antworten.items() if wert.ablauf <= jetzt]
    for key in abgelaufen:
        _gespeicherte_antworten.pop(key, None)
    while len(_gespeicherte_antworten) > _MAX_AUFGABEN:
        _gespeicherte_antworten.popitem(last=False)


def _oeffentliche_aufgabe(aufgabe) -> Aufgabe:
    jetzt = monotonic()
    with _antwort_lock:
        _bereinige_antworten(jetzt)
        _gespeicherte_antworten[aufgabe.id] = _GespeicherteAntwort(
            richtige_antwort=aufgabe.richtige_antwort,
            ablauf=jetzt + _ANTWORT_TTL,
        )
        _gespeicherte_antworten.move_to_end(aufgabe.id)
        _bereinige_antworten(jetzt)
    antworten = [aufgabe.richtige_antwort, *aufgabe.falsche_antworten]
    random.shuffle(antworten)
    return Aufgabe(
        id=aufgabe.id,
        thema=aufgabe.thema,
        frage=aufgabe.frage,
        antworten=antworten,
        hinweis=aufgabe.hinweis,
        punkte=aufgabe.punkte,
    )


@router.post("/generieren", response_model=Aufgabe)
def aufgabe_generieren(anfrage: AufgabeAnfrage):
    _check_generation_budget()
    try:
        return _oeffentliche_aufgabe(generiere_aufgabe(anfrage))
    except Exception:
        logger.exception("Aufgabe konnte nicht generiert werden")
        raise HTTPException(502, "Aufgabe konnte gerade nicht generiert werden.") from None


@router.post("/adaptiv", response_model=Aufgabe)
def aufgabe_adaptiv(anfrage: AdaptiveAnfrage):
    """Generiert eine Aufgabe mit automatisch angepasstem Schwierigkeitsgrad
    basierend auf den letzten Ergebnissen des Profils für dieses Thema."""
    _check_generation_budget()
    try:
        with _performance_lock:
            profil_verlauf = _performance.get(anfrage.profil_name, {})
            verlauf = list(profil_verlauf.get(anfrage.thema.value, []))
            if anfrage.profil_name in _performance:
                _performance.move_to_end(anfrage.profil_name)
        schwierigkeit = _berechne_schwierigkeit(verlauf)
        return _oeffentliche_aufgabe(generiere_aufgabe(AufgabeAnfrage(
            thema=anfrage.thema,
            schwierigkeit=schwierigkeit,
            alter=anfrage.alter,
        )))
    except Exception:
        logger.exception("Adaptive Aufgabe konnte nicht generiert werden")
        raise HTTPException(502, "Aufgabe konnte gerade nicht generiert werden.") from None


@router.post("/pruefen", response_model=AntwortErgebnis)
def antwort_pruefen(daten: AntwortPruefen):
    antwort = daten.antwort.strip()
    if not antwort:
        raise HTTPException(422, "Die Antwort darf nicht leer sein.")

    with _antwort_lock:
        jetzt = monotonic()
        _bereinige_antworten(jetzt)
        aufgabe = _gespeicherte_antworten.get(daten.aufgabe_id)
        if aufgabe is None:
            raise HTTPException(404, "Aufgabe nicht gefunden oder abgelaufen.")

        if aufgabe.ergebnis is not None:
            if aufgabe.antwort.casefold() == antwort.casefold():
                return aufgabe.ergebnis
            raise HTTPException(409, "Für diese Aufgabe wurde bereits eine andere Antwort geprüft.")

        richtig = antwort.casefold() == aufgabe.richtige_antwort.casefold()
        ergebnis = AntwortErgebnis(
            richtig=richtig,
            punkte=10 if richtig else 0,
            erklaerung="Super gemacht! 🌟" if richtig else f"Die richtige Antwort war: {aufgabe.richtige_antwort}",
            ermutigung=random.choice(_ERMUTIGUNG_RICHTIG if richtig else _ERMUTIGUNG_FALSCH),
            richtige_antwort=aufgabe.richtige_antwort,
        )
        aufgabe.antwort = antwort
        aufgabe.ergebnis = ergebnis
        return ergebnis


@router.get("/spaced-repetition/{profil_name}")
def naechstes_thema(profil_name: str):
    """Gibt das Thema zurück, das am meisten Übung benötigt (niedrigste Erfolgsrate)."""
    from app.models.aufgabe import Thema
    with _performance_lock:
        verlauf = {thema: list(werte) for thema, werte in _performance.get(profil_name, {}).items()}
        if profil_name in _performance:
            _performance.move_to_end(profil_name)
    if not verlauf:
        return {"thema": Thema.addition_ohne.value, "grund": "Noch kein Verlauf — starte mit Addition"}

    schwächste = min(
        verlauf.items(),
        key=lambda kv: sum(kv[1]) / len(kv[1]) if kv[1] else 0,
    )
    thema, ergebnisse = schwächste
    rate = round(sum(ergebnisse) / len(ergebnisse) * 100) if ergebnisse else 0
    return {
        "thema": thema,
        "erfolgsrate": rate,
        "grund": f"Erfolgsrate {rate}% — mehr Übung empfohlen",
    }


@router.post("/fortschritt-intern/{profil_name}/{thema}")
def fortschritt_intern_speichern(
    profil_name: str,
    thema: str,
    richtig: bool,
    x_progress_token: str = Header(default=""),
):
    """Protected internal writer for the in-memory spaced-repetition history."""
    if not _INTERNAL_PROGRESS_TOKEN or not hmac.compare_digest(
        x_progress_token, _INTERNAL_PROGRESS_TOKEN
    ):
        raise HTTPException(status_code=404, detail="Route not found.")
    if not profil_name.strip() or len(profil_name) > 40:
        raise HTTPException(status_code=422, detail="Ungültiges Profil.")
    from app.models.aufgabe import Thema
    if thema not in {wert.value for wert in Thema}:
        raise HTTPException(status_code=422, detail="Ungültiges Thema.")

    with _performance_lock:
        if profil_name not in _performance:
            _performance[profil_name] = {}
        _performance.move_to_end(profil_name)
        verlauf = _performance[profil_name].setdefault(thema, [])
        verlauf.append(richtig)
        if len(verlauf) > 10:
            verlauf.pop(0)
        while len(_performance) > _MAX_PROFILES:
            _performance.popitem(last=False)
    return {"status": "ok"}


def _berechne_schwierigkeit(verlauf: list[bool]) -> Schwierigkeit:
    if len(verlauf) < 3:
        return Schwierigkeit.leicht
    rate = sum(verlauf[-5:]) / min(len(verlauf), 5)
    if rate >= 0.8:
        return Schwierigkeit.schwer
    if rate >= 0.5:
        return Schwierigkeit.mittel
    return Schwierigkeit.leicht
