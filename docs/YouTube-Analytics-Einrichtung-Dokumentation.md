# YouTube Analytics API – Einrichtung bis zum erfolgreichen Abruf

*Dieses Dokument kann vollständig in Google Docs eingefügt werden: Datei öffnen, alles markieren, kopieren, in ein neues Google-Dokument einfügen. Überschriften in Docs ggf. als „Überschrift 1/2“ formatieren.*

---

## 1. Ziel

Programmgestützter Abruf von **YouTube Studio–ähnlichen Kennzahlen** (z. B. Watchtime, Aufrufe) über die **YouTube Analytics API**, mit **OAuth 2.0** und einem **Desktop-Client** in Google Cloud.

---

## 2. Übersicht der Komponenten

| Komponente | Rolle |
|------------|--------|
| **Google Cloud Projekt** | Container für APIs und OAuth-Einstellungen |
| **YouTube Analytics API** | Liefert Metriken (Watchtime, Views, …) |
| **OAuth-Zustimmungsbildschirm** | Definiert App-Name, Scopes, Testnutzer |
| **OAuth-Client (Desktop)** | Client-ID und Client-Secret für lokales Python-Skript |
| **Python-Skript** | Startet OAuth, speichert Token, ruft Reports ab |

---

## 3. Google Cloud: Projekt anlegen

1. [Google Cloud Console](https://console.cloud.google.com/) öffnen.
2. Neues **Projekt** erstellen oder bestehendes wählen (z. B. `youtube-statics-from-cursor`).
3. Sicherstellen, dass dieses Projekt **aktiv** ist (Projektauswahl oben).

---

## 4. APIs aktivieren

Folgende APIs für das Projekt **aktivieren** („API aktivieren“ / „Enable“):

| API | Zweck |
|-----|--------|
| **YouTube Analytics API** | Pflicht für Watchtime & Co. |
| **YouTube Data API v3** | Optional, z. B. Kanal-/Video-Metadaten |

**Hinweis:** Ohne aktivierte **YouTube Analytics API** erscheint u. a. der Fehler `accessNotConfigured` / „API has not been used in project … or it is disabled“.

---

## 5. OAuth-Zustimmungsbildschirm

**Pfad:** APIs & Dienste → OAuth-Zustimmungsbildschirm

1. Nutzertyp: typischerweise **Extern** (für persönliche Nutzung).
2. App-Informationen: App-Name, Support-E-Mail, Entwicklerkontakt ausfüllen.
3. **Bereiche (Scopes)** hinzufügen, u. a.:
   - `https://www.googleapis.com/auth/yt-analytics.readonly`
4. Speichern.

### Testnutzer (während App im Status „Testing“)

- Nur eingetragene **Testnutzer** dürfen sich anmelden.
- **Pfad:** OAuth-Zustimmungsbildschirm → Bereich **Testnutzer** → E-Mail-Adressen hinzufügen.
- **Wichtig:** Exakt die **Google-Konto-E-Mail**, mit der du dich bei Google/YouTube anmeldest (Primäradresse prüfen unter [myaccount.google.com](https://myaccount.google.com/)).

**Typische Fehler:**

| Symptom | Ursache / Lösung |
|---------|-------------------|
| **403 access_denied**, Hinweis auf nicht abgeschlossene Überprüfung | App im Testmodus; deine E-Mail fehlt unter **Testnutzer**. |
| Meldung „nicht berechtigt / not eligible“ für eine E-Mail | Falsche oder keine Google-Identität; andere Primäradresse verwenden; Konto prüfen. |

---

## 6. OAuth-Client (Desktop) erstellen

**Pfad:** APIs & Dienste → Anmeldedaten → Anmeldedaten erstellen → **OAuth-Client-ID**

1. Anwendungstyp: **Desktop-App**.
2. Namen vergeben (z. B. „Desktop-Client 1“).
3. Erstellen.

Auf der Client-Detailseite:

- **Client-ID** und **Clientschlüssel** einsehen.
- **JSON herunterladen** (Download beim Clientschlüssel / gesamte Client-Konfiguration).

Die Datei lokal als **`client-secret.json`** im Projektordner speichern (Dateiname kann variieren; das Skript erwartet diesen Namen).

---

## 7. Lokales Projekt (Python)

**Projektordner** (Beispiel): `Check Youtube Cursor`

### Dateien

| Datei | Inhalt |
|-------|--------|
| `client-secret.json` | Von Google heruntergeladene OAuth-Desktop-Credentials (**nicht** öffentlich teilen, nicht ins Repository committen). |
| `token.json` | Wird nach **erstem erfolgreichen Login** automatisch angelegt; enthält Zugriffs- und Refresh-Token (**geheim halten**). |
| `fetch_youtube_analytics.py` | Skript: OAuth, API-Aufruf. |
| `requirements.txt` | Python-Abhängigkeiten (`google-api-python-client`, `google-auth-oauthlib`, …). |
| `.gitignore` | Sollte `client-secret.json` und `token.json` ignorieren. |

### Abhängigkeiten installieren

```text
pip install -r requirements.txt
```

### Erster Lauf (Browser-Login)

```text
python fetch_youtube_analytics.py
python fetch_youtube_analytics.py --days 90
```

Der Parameter `--days 90` entspricht in etwa **drei Monaten** (rückwärts ab heute).

- Browser öffnet sich (oder URL wird angezeigt).
- Mit dem **YouTube-Kanal-Konto** anmelden und Zugriff erlauben.
- Anschließend liegt **`token.json`** vor; weitere Läufe meist **ohne** erneuten Browser.

---

## 8. Fehlerbehebung (Chronologie im Projekt)

| Problem | Lösung |
|---------|--------|
| **403 access_denied** (App nicht verifiziert) | Testnutzer-E-Mail in OAuth-Zustimmungsbildschirm eintragen. |
| Testnutzer-E-Mail „nicht berechtigt“ | Primäradresse des Google-Kontos verwenden; Konto muss gültig sein. |
| **YouTube Analytics API … disabled / not used** | API im **gleichen** Cloud-Projekt wie die OAuth-Client-ID **aktivieren**, einige Minuten warten, erneut ausführen. |
| Token abgelaufen | Skript erneut starten; bei gültigem Refresh-Token erfolgt oft automatische Erneuerung. |

---

## 9. Erfolgreicher Abruf (Referenz)

Wenn API aktiv und Token gültig ist, liefert das Skript JSON der Form **youtubeAnalytics#resultTable**, u. a.:

- **estimatedMinutesWatched** – Watchtime in Minuten (Zeitraum abhängig von Skripteinstellung)
- **views** – Aufrufe
- **averageViewDuration** – durchschnittliche Wiedergabedauer (Sekunden)
- **averageViewPercentage** – durchschnittlicher Anteil des Videos, der angesehen wurde (Prozent)

Beispiel-Zeitraum (konfigurierbar): z. B. letzte 28 Tage oder **90 Tage** (ca. drei Monate) für Auswertungen.

---

## 10. Sicherheit

- **client-secret.json** und **token.json** wie Passwörter behandeln.
- Bei Verlust oder Leak: In Google Cloud **Clientschlüssel rotieren**, OAuth-Zugriff unter [Google-Konto](https://myaccount.google.com/permissions) widerrufen.
- Projektordner nicht ungeschützt in Cloud oder öffentliche Repos legen.

---

## 11. Kurz-Checkliste

1. Cloud-Projekt gewählt  
2. **YouTube Analytics API** (und ggf. Data API) aktiviert  
3. OAuth-Zustimmungsbildschirm mit Scope **yt-analytics.readonly**  
4. Testnutzer: eigene Google-E-Mail eingetragen (bei Testing)  
5. OAuth **Desktop-Client** erstellt, **JSON** als `client-secret.json`  
6. `pip install -r requirements.txt`  
7. `python fetch_youtube_analytics.py` → einmal anmelden → `token.json`  
8. Erneuter Lauf → JSON mit Kennzahlen  

---

*Stand: erfolgreicher Testabruf nach Aktivierung der YouTube Analytics API und gültigem OAuth-Token.*
