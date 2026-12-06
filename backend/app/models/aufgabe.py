from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Thema(str, Enum):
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


class AufgabeAnfrage(RequestModel):
    thema: Thema
    schwierigkeit: Schwierigkeit = Schwierigkeit.mittel
    alter: int = Field(default=8, ge=6, le=12)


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
    frage: str
    richtige_antwort: str
    falsche_antworten: list[str]
    hinweis: str
    punkte: int = 10


class AntwortPruefen(RequestModel):
    aufgabe_id: str = Field(min_length=36, max_length=36)
    antwort: str = Field(min_length=1, max_length=200)


class AntwortErgebnis(BaseModel):
    richtig: bool
    punkte: int
    erklaerung: str
    ermutigung: str = ""
    richtige_antwort: str


class Profil(RequestModel):
    name: str = Field(min_length=1, max_length=40)
    avatar: str = Field(default="🦁", max_length=16)


class FortschrittEintrag(RequestModel):
    profil_name: str = Field(min_length=1, max_length=40)
    thema: Thema
    richtig: bool
    punkte: int = Field(ge=0, le=1000)
    schwierigkeit: Schwierigkeit = Schwierigkeit.mittel


class AdaptiveAnfrage(RequestModel):
    profil_name: str = Field(min_length=1, max_length=40)
    thema: Thema
    alter: int = Field(default=8, ge=6, le=12)
