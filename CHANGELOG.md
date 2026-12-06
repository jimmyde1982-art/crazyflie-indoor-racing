# Änderungen

Hier steht, was sich zwischen den Versionen geändert hat.

## Unveröffentlicht

### Neu
- Automatische Tests auf GitHub (Linux und Windows) bei jedem Push und Pull Request
- `CONTRIBUTING.md` mit Anleitung zum Mitmachen
- Vorlagen für Issues (Fehler, Idee) und Pull Requests
- `requirements-dev.txt` für die Prüfwerkzeuge (pytest, ruff, mypy)
- README: Badges und Inhaltsverzeichnis

### Geändert
- `flow_ranger_recorder.py` auf Version 3.3:
  - Nachfliegen mit Wegkorrektur (Position und Richtung, höchstens 0,2 m/s und 30 °/s; aus bei mehr als 1 m oder 45° daneben)
  - Kalman-Reset vor dem Start wird geprüft, Startpunkt ausdrücklich auf x = y = 0
  - Abstandsfilter: ungültige Messung (32767) nach nahem Wert wird bis 1 s gehalten, Werte unter 3 cm zählen je nach Verlauf als „ganz nah“ oder Ausreißer
  - Notlandung nur bei zwei verschiedenen Messungen unter 10 cm oder 0,12 s darunter (Drohnenzeit)
  - Aktiver Deckenschutz (sinkt bei weniger als 40 cm frei), Möbelkanten werden herausgerechnet, Steigen mit Vorlauf
  - Schwebegas der vier Motoren wird gemessen, Warnung bei wenig Reserve
  - Neue Startoption `maxakku` (ohne Akkuprüfung)
- `30_fliegen.py`: schnelleres Drehen (MAX_YAW 90 → 150 °/s), Imports und `print()` aufgeräumt
- `tests/test_bremsen.py`: Sensorwerte laufen jetzt wie im Flug durch den Abstandsfilter; zwei neue Tests für den Filter
- `ruff check` ist in der GitHub-Prüfung jetzt verbindlich (vorher nur Hinweis)
- pytest, ruff und mypy sind in `requirements-dev.txt` auf feste Versionen
  festgelegt, damit ein Werkzeug-Update die Prüfung nicht ohne Codeänderung
  rot färbt

### Behoben
- `30_fliegen.py`: Importe sortiert, zwei Vergleiche umgedreht und die
  Schleifenvariable `l` in `logger` umbenannt (ruff-Meldungen)
- Typ-Angaben für `_zeilen`, `decke_puffer`, `verlauf` und `nullpunkt`
  ergänzt – mypy läuft damit ohne Meldung durch
- `flow_ranger_recorder.py`: Lambda durch eine Funktion ersetzt (ruff-Meldung)
- README: Funkadresse gilt für alle vier Flugskripte; interne Upload-Anleitung
  `ANLEITUNG.txt` entfernt

## 2026-09 – Erste Version

- `race_indoor.py`, `30_fliegen.py`, `xbox_fly3.py`, `strecken.py`
- `flow_ranger_recorder.py`, `flow_ranger_heimflug.py`, `flug_auswerten.py`
- Tests für Bremsen, Funk, Heimweg, Strecken, Nachflug und Flugauswertung
