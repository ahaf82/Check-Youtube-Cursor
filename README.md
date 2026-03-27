# YouTube Analytics Toolkit

Lokales Toolkit zum Abrufen und Auswerten von YouTube-Kanal-Statistiken
per **YouTube Analytics API** und **YouTube Data API v3** (OAuth 2.0).

## Ordnerstruktur

```
Check Youtube Cursor/
├── credentials/            # OAuth-Secrets (NICHT ins Repo committen)
│   ├── client-secret.json  # Von Google Cloud heruntergeladen
│   └── token.json          # Wird beim ersten Login automatisch erzeugt
├── scripts/                # Python-Skripte
│   ├── yt_auth.py          # Gemeinsame OAuth-Konfiguration
│   ├── fetch_youtube_analytics.py   # Kanal-Kennzahlen (Watchtime, Views, …)
│   ├── compare_recent_videos.py     # Letzte 5 vs. vorherige 5 Uploads
│   └── analyze_all_videos.py        # Alle Videos: Themen, Aufrufe, Watchtime
├── docs/                   # Dokumentation & Analyse-Ergebnisse
│   ├── YouTube-Analytics-Einrichtung-Dokumentation.md
│   └── Kanal-Analyse-Ergebnisse.md
├── output/                 # Generierte JSON-Reports (optional)
├── requirements.txt        # Python-Abhängigkeiten
├── .gitignore              # Ignoriert credentials/, output/, etc.
└── README.md               # Diese Datei
```

## Einrichtung

### 1. Voraussetzungen

- Python 3.11+
- Google Cloud-Projekt mit aktivierten APIs:
  - **YouTube Analytics API**
  - **YouTube Data API v3**
- OAuth-Desktop-Client (JSON → `credentials/client-secret.json`)

Siehe `docs/YouTube-Analytics-Einrichtung-Dokumentation.md` für die
vollständige Schritt-für-Schritt-Anleitung.

### 2. Abhängigkeiten installieren

```bash
pip install -r requirements.txt
```

### 3. Erster Login (einmalig)

```bash
python scripts/fetch_youtube_analytics.py
```

Browser öffnet sich → mit dem YouTube-Kanal-Konto anmelden → Zugriff erlauben.
Danach liegt `credentials/token.json` vor; weitere Läufe ohne Browser.

## Skripte

### Kanal-Kennzahlen abrufen

```bash
python scripts/fetch_youtube_analytics.py            # Letzte 28 Tage
python scripts/fetch_youtube_analytics.py --days 90   # Letzte 90 Tage
```

### Letzte 5 vs. vorherige 5 Uploads vergleichen

```bash
python scripts/compare_recent_videos.py
```

### Alle Videos analysieren (Themen, Aufrufe, Watchtime)

```bash
python scripts/analyze_all_videos.py
python scripts/analyze_all_videos.py > output/report.json
```

## Sicherheit

- `credentials/` enthält Secrets – **niemals** committen oder teilen.
- Bei Leak: Clientschlüssel in Google Cloud rotieren, `token.json` löschen.
