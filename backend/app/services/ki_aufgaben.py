import json
import os
import uuid

from google import genai
from google.genai import types

from app.models.aufgabe import AufgabeAnfrage, AufgabeGeneriert, Thema

MODEL = "gemini-3.5-flash-lite"

THEMA_BESCHREIBUNG = {
    Thema.hunderterraum:    "Zahlen von 1 bis 100 erkennen, darstellen und vergleichen",
    Thema.addition_ohne:    "Zweistellige Zahlen addieren ohne Zehnerüberschreitung (z.B. 23 + 15)",
    Thema.addition_mit:     "Zweistellige Zahlen addieren mit Zehnerüberschreitung (z.B. 27 + 15)",
    Thema.subtraktion_ohne: "Zweistellige Zahlen subtrahieren ohne Zehnerüberschreitung (z.B. 45 - 23)",
    Thema.subtraktion_mit:  "Zweistellige Zahlen subtrahieren mit Zehnerüberschreitung (z.B. 42 - 15)",
    Thema.rechenmauer:      "Rechenmauer: untere Zahlen addieren ergeben die obere Zahl",
    Thema.einmaleins:       "Einmaleins Multiplikation (Tabellen 2 bis 10)",
    Thema.division:         "Kleine Mengen fair aufteilen und passende Malaufgaben finden; mit anschaulichen Beispielen, ohne Rest-Schreibweise",
    Thema.geld:             "Rechnen mit Euro und Cent (kaufen, Wechselgeld berechnen)",
    Thema.uhrzeit:          "Uhrzeiten im Alltag lesen: zuerst volle und halbe Stunden, danach Minuten in kleinen Schritten",
    Thema.sachaufgaben:     "Kurze Alltagsaufgaben mit einer klaren Frage; Informationen erkennen und einen passenden Rechenschritt wählen",
    Thema.geometrie:        "Formen in der Umgebung erkennen und mit einfachen Worten nach Seiten und Ecken beschreiben; keine Formeln für Fläche oder Umfang",
    Thema.zahlenstrahl:     "Zahlenstrahl: Zahlen einordnen, Abstände berechnen, Vorgänger und Nachfolger",
    Thema.groessen:         "Größen und Einheiten: Länge (cm/m/km), Gewicht (g/kg), Volumen (ml/l)",
    Thema.brueche:          "Hälften und Viertel an gleich großen Teilen eines vertrauten Ganzen erkennen; keine Bruchrechnung oder abstrakten Regeln",
    Thema.muster:           "Muster und Folgen: Zahlenfolgen fortsetzen, Regeln erkennen und beschreiben",
}

_ERMUTIGUNG_RICHTIG = [
    "Richtig — du hast die Aufgabe aufmerksam gelöst.",
    "Genau! Deine Strategie hat geholfen.",
    "Das stimmt. Du bist Schritt für Schritt vorgegangen.",
    "Du hast die passende Antwort gefunden.",
    "Richtig gelöst — gute Arbeit.",
]

_ERMUTIGUNG_FALSCH = [
    "Noch nicht — schau dir den Hinweis und den Lösungsweg an.",
    "Diese Antwort passt noch nicht. Ein anderer Denkweg kann helfen.",
    "Fehler sind Hinweise darauf, was wir als Nächstes üben können.",
    "Du kannst die Erklärung ansehen und die Strategie bei der nächsten Aufgabe nutzen.",
    "Die Aufgabe war knifflig. Nimm dir Zeit für den Lösungsweg.",
]


def generiere_aufgabe(anfrage: AufgabeAnfrage) -> AufgabeGeneriert:
    thema_text = THEMA_BESCHREIBUNG[anfrage.thema]

    prompt = f"""Du bist ein Grundschullehrer. Erstelle EINE Mathematikaufgabe für ein {anfrage.alter}-jähriges Kind.

Thema: {thema_text}
Schwierigkeit: {anfrage.schwierigkeit.value}

Antworte NUR mit diesem JSON-Format (kein Markdown, kein Text davor/danach):
{{
  "frage": "Die Aufgabenstellung als einfacher Text",
  "richtige_antwort": "Die korrekte Antwort",
  "falsche_antworten": ["Falsche Antwort 1", "Falsche Antwort 2", "Falsche Antwort 3"],
  "hinweis": "Ein kurzer Hinweis, der einen nächsten Denkschritt anbietet, ohne die Lösung zu verraten",
  "erklaerung": "Eine kurze, verständliche Erklärung des Lösungswegs in ein bis zwei Schritten",
  "punkte": 10
}}

Pädagogische Leitlinien:
- Sprache: Deutsch, kurze konkrete Sätze, passend zum angegebenen Alter
- Stelle genau eine klare Aufgabe zu einem Lernziel; vermeide unnötige Leselast und trickreiche Formulierungen
- Nutze bei jüngeren Kindern vertraute Gegenstände oder eine kurze Alltagssituation; gehe vom anschaulichen Beispiel zum Rechenschritt
- Der Hinweis nennt einen möglichen nächsten Schritt, aber nicht die Lösung
- Die Erklärung zeigt den Denkweg in höchstens zwei kleinen Schritten und nennt das Ergebnis
- Schwierigkeit leicht: ein überschaubarer Schritt mit viel Vertrautem; mittel: ein ähnlicher Schritt mit etwas weniger Hilfe; schwer: eine überschaubare Erweiterung mit weiterhin verständlicher Sprache
- Keine Beschämung, Vergleiche, Zeitdruck, Fähigkeitsurteile oder Formulierungen wie "Mathe-Genie"
- Keine Annahme, dass dieses einzelne Alter automatisch einen bestimmten Lehrplanstand bedeutet
- Falsche Antworten sollen plausibel aber eindeutig falsch sein
- Bei Sachaufgaben: kurze, verständliche und respektvolle Alltagssituation"""

    client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )

    data = json.loads(response.text)
    frage = data.get("frage")
    hinweis = data.get("hinweis")
    erklaerung = data.get("erklaerung")
    if not isinstance(frage, str) or not frage.strip() or len(frage) > 500:
        raise ValueError("Die KI-Aufgabe braucht eine gültige Frage mit höchstens 500 Zeichen.")
    if not isinstance(hinweis, str) or not hinweis.strip() or len(hinweis) > 300:
        raise ValueError("Die KI-Aufgabe braucht einen gültigen Hinweis mit höchstens 300 Zeichen.")
    if not isinstance(erklaerung, str) or not erklaerung.strip() or len(erklaerung) > 500:
        raise ValueError("Die KI-Aufgabe braucht eine kurze Erklärung mit höchstens 500 Zeichen.")

    richtige_antwort = str(data.get("richtige_antwort", "")).strip()
    falsche_antworten = data.get("falsche_antworten")
    if not richtige_antwort or not isinstance(falsche_antworten, list) or len(falsche_antworten) != 3:
        raise ValueError("Die KI-Aufgabe muss genau eine Lösung und drei falsche Antworten enthalten.")

    falsche_antworten = [str(antwort).strip() for antwort in falsche_antworten]
    alle_antworten = [richtige_antwort, *falsche_antworten]
    if any(not antwort for antwort in alle_antworten) or len({a.casefold() for a in alle_antworten}) != 4:
        raise ValueError("Die KI-Aufgabe muss vier unterschiedliche, nicht-leere Antworten enthalten.")

    return AufgabeGeneriert(
        id=str(uuid.uuid4()),
        thema=anfrage.thema,
        frage=frage.strip(),
        richtige_antwort=richtige_antwort,
        falsche_antworten=falsche_antworten,
        hinweis=hinweis.strip(),
        erklaerung=erklaerung.strip(),
        punkte=10,
    )
