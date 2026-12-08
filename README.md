# 🌟 Lernsterne

Eine browserbasierte Lernapp für Grundschulkinder. Der aktuelle Lernplan ist auf **Klasse 2** ausgerichtet. Kinder können in kurzen Einheiten üben, Sterne sammeln und zwischen Lernfächern und Spielen wechseln.

**Live:** [App](https://enesdoudouzi-sys.github.io/antona) · [API-Status](https://antona.onrender.com/health) · [API-Dokumentation](https://antona.onrender.com/docs)

> Die Vorschau ist eine gestaltete Illustration der App-Oberfläche, kein aktueller Bildschirmfoto.

![Illustration der Lernsterne App](frontend/preview.svg)

## Was in der App steckt

- **14 Mathe-Level:** Mengen und Zahlbilder, Plus und Minus bis 100, Zehnerübergang, Einmaleins, Vergleichen, Geld, Zahlenstrahl und Sachaufgaben.
- **Weitere Lernbereiche:** Deutsch, Uhrzeit, Englisch, Denken, Sachwissen, Musik und Geografie.
- **Spielmenü in drei Gruppen:** Mathe-Spiele wie Zahlen-Ballons und Blitzrechnen; Denkspiele wie Memory, Sudoku und Labyrinth; Spaß- und Kreativspiele wie Karten-Spiel, Rennen, Avatar und Malen.
- **Konzentrationstraining:** kurze Aufgaben zu Sehen, Merken, Mustern und Reihenfolgen.
- **Profile und Fortschritt:** mehrere Kinderprofile; Lernstand und Spielmünzen werden im Browser gespeichert.
- **KI-Aufgaben:** zusätzliche Matheaufgaben werden über das Backend generiert. Die Antwort wird serverseitig geprüft.
- **Installierbare Web-App:** die Oberfläche kann als PWA auf unterstützten Geräten installiert werden.

Die Spielauswahl und der Lernplan sind in der App enthalten und brauchen für sich genommen keinen KI-Schlüssel. Die KI-Aufgaben benötigen ein erreichbares Backend mit gültigem `GOOGLE_API_KEY`.

## KI und Backend

Das Frontend liegt unter `frontend/` und wird unabhängig vom FastAPI-Backend bereitgestellt. Der Aufgabenservice nutzt Googles Gemini API mit dem Modell `gemini-3.5-flash-lite`. Generierte Lösungen werden beim Erstellen serverseitig hinterlegt; beim Prüfen sendet das Frontend die Aufgaben-ID und die Kinderantwort an das Backend. Die richtige Antwort wird nicht als Teil der ursprünglichen öffentlichen Aufgabe ausgeliefert.

Die Antwort-Zwischenspeicherung des Backends ist flüchtig und auf einen einzelnen Prozess begrenzt. Ein Neustart oder mehrere Backend-Instanzen können dazu führen, dass eine noch offene Aufgabe erneut geladen werden muss.

## Lokal starten

### Backend

Voraussetzung: Python 3.11 oder neuer.

```bash
git clone https://github.com/enesdoudouzi-sys/antona.git
cd antona/backend
cp .env.example .env
# GOOGLE_API_KEY und die drei SUPABASE-Werte in .env eintragen
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Die API-Dokumentation ist danach unter [http://localhost:8000/docs](http://localhost:8000/docs) erreichbar.

Geschützte Fortschritts- und Adaptiv-Routen benötigen ein Supabase-Projekt:

- `SUPABASE_URL`: Projekt-URL.
- `SUPABASE_ANON_KEY`: öffentlicher anon-/publishable-Key; wird nur zum Prüfen des Bearer-Tokens über Supabase Auth verwendet.
- `SUPABASE_SERVICE_ROLE_KEY`: geheimer serverseitiger service-role-Key für den Datenbankzugriff. Niemals im Frontend veröffentlichen.

Die Migration `backend/supabase/migrations/0001_progress_data.sql` muss einmal im SQL Editor des Projekts ausgeführt werden. Sie legt Fortschritts- und Adaptiv-Leistungstabellen mit Benutzerbesitz, Indizes und Row-Level Security an. Ohne gültige Supabase-Konfiguration schlagen geschützte Routen geschlossen fehl. Clients müssen für diese Routen ein Supabase-Access-Token als `Authorization: Bearer <access-token>` senden. Die Identität wird bei Supabase Auth serverseitig geprüft; Profilnamen gruppieren Daten nur innerhalb dieses authentifizierten Kontos.

### Frontend

Für die lokale Oberfläche einen einfachen HTTP-Server im Repository-Ordner starten:

```bash
python3 -m http.server 3000
```

Dann [http://localhost:3000](http://localhost:3000) öffnen. Die Startseite leitet zur App unter `frontend/` weiter. Für lokale KI-Aufgaben muss das Frontend auf die lokal laufende API zeigen.

### Backend-Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

## API-Routen

| Methode | Route | Zweck |
|---|---|---|
| `GET` | `/health` | Status des API-Dienstes |
| `POST` | `/aufgaben/generieren` | KI-Aufgabe für ein Thema erzeugen |
| `POST` | `/aufgaben/adaptiv` | Aufgabe mit adaptiver Auswahl erzeugen (Supabase-Anmeldung erforderlich) |
| `POST` | `/aufgaben/pruefen` | Antwort zur zuvor erzeugten Aufgabe serverseitig prüfen |
| `GET` | `/aufgaben/spaced-repetition/{profil}` | Eigenes Übungsthema anhand gespeicherter Leistungsdaten auswählen (Supabase-Anmeldung erforderlich) |
| `POST` | `/aufgaben/fortschritt-intern/{profil}/{thema}?richtig={bool}` | Eigenes Adaptiv-Ergebnis speichern (Supabase-Anmeldung erforderlich) |
| `POST` | `/fortschritt/` | Eigenen Lernfortschritt speichern (Supabase-Anmeldung erforderlich) |
| `GET` | `/fortschritt/{profil}` | Eigenen Lernfortschritt abrufen (Supabase-Anmeldung erforderlich) |
| `GET` | `/docs` | Interaktive FastAPI-Dokumentation |

Fortschritt und adaptive Leistungsdaten des Backends liegen persistent in Supabase Postgres und werden nach der serverseitig verifizierten Benutzer-ID isoliert. Das Kinderprofil und der Fortschritt der normalen App werden weiterhin lokal im Browser verwaltet; lokale Profile gewähren keinen Zugriff auf Backend-Daten. Der bisherige Cloud-Sync über einen frei wählbaren Sync-Code ist deaktiviert; für den Gerätewechsel bleiben lokale Sicherungsdatei und Sicherungs-Code verfügbar.

## Projektstruktur

```
antona/
├── backend/          # FastAPI und KI-Aufgabengenerator
│   ├── app/api/      # API-Routen
│   ├── app/models/   # Datenmodelle
│   ├── app/services/ # Gemini-Anbindung
│   └── tests/        # API-Tests
├── frontend/
│   ├── index.html    # Lernapp
│   ├── sw.js         # PWA-Service-Worker
│   ├── manifest.webmanifest
│   └── preview.svg   # gestaltete App-Illustration
└── README.md
```

## Lizenz

MIT — siehe [LICENSE](LICENSE).
