from enum import Enum
from pydantic import BaseModel, Field


class Thema(str, Enum):
    # Bestehende Themen
    hunderterraum = "hunderterraum"
    addition_ohne = "addition_ohne_ueberschreitung"
    addition_mit = "addition_mit_ueberschreitung"
    subtraktion_ohne = "subtraktion_ohne_ueberschreitung"
    subtraktion_mit = "subtraktion_mit_ueberschreitung"
    rechenmauer = "rechenmauer"
    einmaleins = "einmaleins"
    division = "division"
    geld = "geld"
    uhrzeit = "uhrzeit"
    # Neue Themen
    sachaufgaben = "sachaufgaben"
    geometrie = "geometrie"
    zahlenstrahl = "zahlenstrahl"
    groessen = "groessen"
    brueche = "brueche"
    muster = "muster"


class Schwierigkeit(str, Enum):
    leicht = "leicht"
    mittel = "mittel"
    schwer = "schwer"


class AufgabeAnfrage(BaseModel):
    model_config = {"extra": "forbid"}

    thema: Thema
    schwierigkeit: Schwierigkeit = Schwierigkeit.mittel
    alter: int = Field(default=8, ge=6, le=14)


class Aufgabe(BaseModel):
    """Öffentliche Aufgabe ohne separat ausgewiesene Lösung."""
    id: str
    thema: Thema
    frage: str
    antworten: list[str]
    hinweis: str
    punkte: int = 10


class AufgabeGeneriert(BaseModel):
    """Interne Aufgabe mit Lösung; wird nie direkt an Clients ausgegeben."""
    id: str
    thema: Thema
    frage: str = Field(min_length=1, max_length=500)
    richtige_antwort: str = Field(min_length=1, max_length=120)
    falsche_antworten: list[str] = Field(min_length=3, max_length=3)
    hinweis: str = Field(min_length=1, max_length=300)
    erklaerung: str = Field(
        default="Lass uns den Lösungsweg Schritt für Schritt ansehen.",
        min_length=1,
        max_length=500,
    )
    punkte: int = Field(default=10, ge=0, le=100)


class AntwortPruefen(BaseModel):
    model_config = {"extra": "forbid"}

    aufgabe_id: str = Field(min_length=1, max_length=64)
    antwort: str = Field(min_length=1, max_length=200)


class AntwortErgebnis(BaseModel):
    richtig: bool
    punkte: int
    erklaerung: str
    ermutigung: str = ""
    richtige_antwort: str


class Profil(BaseModel):
    name: str
    avatar: str = "🦁"


class FortschrittEintrag(BaseModel):
    model_config = {"extra": "forbid"}

    profil_name: str = Field(min_length=1, max_length=40)
    thema: Thema
    richtig: bool
    punkte: int = Field(ge=0, le=100)
    schwierigkeit: Schwierigkeit = Schwierigkeit.mittel


class AdaptiveAnfrage(BaseModel):
    model_config = {"extra": "forbid"}

    profil_name: str = Field(min_length=1, max_length=40)
    thema: Thema
    alter: int = Field(default=8, ge=6, le=14)
