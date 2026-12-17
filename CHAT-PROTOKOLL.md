# 💬 Chat-Protokoll – Pi Sprachassistent

**Plattform:** Arena.ai (Agent Mode) · **Datum:** 16.12.2026 · **Sprache:** Deutsch
**Projekt:** `rpi-voice-assistant/` · **Stand nach diesem Chat:** funktionsfähiges Projekt inkl. Android-APK + PWA, bereit für Deployment auf den Pi

---

## 1. Chronologischer Verlauf

### Nachricht 1 – Anfrage
> User: Hat einen RPi 4 und möchte ein lokales Modell mit Live Voice Chat; weiß noch nicht,
> wie der Chat aktiviert werden soll („merk dir das"); genauere Infos folgen.

**Reaktion:** Projektnotiz `rpi-voice-chat-notes.md` angelegt, offene Punkte notiert
(Aktivierungsart, RAM, Sprache, Interface).

### Nachricht 2 – Anforderungen
> Hauptverwendung: Google Kalender, News, Notizen, Microsoft Teams, Technikfragen.
> Ausgabe über Lautsprecher/AUX, Web-UI für Textfragen (optional), Modell darf Cloud sein,
> aber möglichst kostenlos ohne Abo, Aktivierung mit einem Knopf (roter Tischknopf – machbar?),
> RAM ~4 GB, Sprache Deutsch mit etwas Englisch.

**Recherche-Ergebnisse:**
- **Free-Tier-LLMs ohne Kreditkarte** (Dez 2026): Groq (1.000 Req/Tag, 30 RPM, **Whisper-STT gratis**,
  keine Datennutzung zum Training), Google Gemini Free (Daten dürfen für Produktverbesserung genutzt
  werden), OpenRouter `:free` nur 50 Req/Tag → zu wenig für Dauerbetrieb.
- **Teams:** Office-365-Connectors/Incoming-Webhooks wurden **Mai 2026 abgeschaltet** → Ersatz fürs
  Posten: Workflows-App; fürs **Lesen**: Microsoft Graph API + Azure-App-Registrierung (kostenlos).
- **Antwort auf die Knopf-Frage:** Ja! Roter Arcade-Taster an GPIO (Pin 11 = GPIO17 + Pin 9 = GND,
  interner Pull-Up, kein Widerstand nötig), ~5–10 €, Tischmontage möglich.

**Ask-User-Fragen & Antworten:**
| Frage | Antwort |
|---|---|
| Wo soll das Modell laufen? | **Hybrid** (Cloud-Free als Hauptmodell, lokales als Fallback) |
| Welche Notizen? | **Google Keep** |
| Teams wie tief? | **Posten + lesen** (Graph API) |
| Mikrofon? | **Noch keins** → auf die Einkaufsliste |

### Nachricht 3 – „Was brauchst du für den Code?"
**Reaktion:** Erklärt: Fürs Schreiben nichts (Secrets laufen über `.env`); fürs Laufen später
Groq-Key, Google-OAuth, Keep-Token, Azure-App. Drei Präferenzen abgefragt:

| Frage | Antwort |
|---|---|
| Knopf-Modus | **Halten = sprechen** (Walkie-Talkie) |
| News-Quellen | **Österreich/Allgemein** |
| Antwortstil | **Ausführlich (verbose)** |

**Umgesetzt:** Komplettes Projekt gebaut und getestet:
- Pipeline (Knopf → arecord → STT → LLM → Piper-TTS → AUX), Web-UI, GPIO-Handler,
  Tools Kalender/News/Keep/Teams, Hybrid-LLM (Groq → Ollama), Setup-Scripts, systemd, README.
- **Tests:** Server + Status-API + Chat-Endpunkt + News-Tool live geprüft.
  Kurier-Feed war tot (404) → durch `rss.orf.at/oesterreich.xml` ersetzt; alle Feeds liefern.

### Nachricht 4 – „Mach eine Android-APK mit der Web-UI als App"
**Umgesetzt:**
- Android-Toolchain frisch installiert (cmdline-tools, platform-34, build-tools-34).
- WebView-Wrapper-App `at.rpivoice.assistant` (Java, minSdk 24): fragt beim Start nach der
  Pi-URL, Menü „Server ändern"/„Neu laden", Zurück-Navigation, cleartext-LAN erlaubt.
- **APK manuell gebaut ohne Gradle** (aapt2 → javac → d8 → zipalign → apksigner), 61 KB,
  Debug-signiert, Badging verifiziert (Package, Label „Pi Assistent", Launcher-Activity).
- Eigene App-Icons generiert (roter Knopf + Mikrofon), für APK und PWA aufbereitet.
- **PWA** ergänzt: `manifest.webmanifest`, Service Worker (`/sw.js`, Root-Scope nötig →
  eigene FastAPI-Route), Icons → „App installieren" im Handy-Browser.
- Behobene Bugs unterwegs: javac US-ASCII-Encoding, `jar` nicht auf PATH, Icons im falschen
  StaticFiles-Verzeichnis, HEAD-Requests (405 bei FastAPI, unkritisch).

### Nachricht 5 – „Wo ist die Datei?"
**Ursache:** `build/`-Ordner werden im Arena-Workspace grundsätzlich nicht angezeigt.
**Fix:** APK nach `android-app/rpi-voice-assistant.apk` (sichtbar) kopiert; `build_apk.sh`
kopiert künftige Bauten automatisch dorthin; Doku aktualisiert.

### Nachricht 6 – „Speicher wird knapp"
**Reinigung: ~701 MB → ~1,2 MB.** Gelöscht: `~/android-sdk` (424 MB), `~/.android`
(274 MB Google-Cache), Build-Zwischenstände, pip-Cache. APK + `debug.keystore` blieben erhalten.
Neu: `android-app/setup_sdk.sh` (SDK nur bei Bedarf nachladen, danach wieder löschen).
Icon von 915 KB auf 509 KB quantisiert.

### Nachricht 7 – „ZIP + GitHub in anderem Chat?"
**Ergebnis:** Arena-GitHub-Connector ist **nicht verfügbar** (geprüft: `unsupported`).
Stattdessen: Git-Repo vorbereitet und ein ZIP-Backup `rpi-voice-assistant.zip` erzeugt. Dieses damalige ZIP enthielt Projektdateien, APK, eingebettete Git-Historie und den Android-Debug-Signaturschlüssel; es enthielt keine persönliche `.env`-Datei. Das Archiv wurde im späteren Ausbau entpackt und aus der Repository-Wurzel entfernt.

### Nachricht 8 – „Chat in die Datei komprimieren"
→ Diese Datei (`CHAT-PROTOKOLL.md`), vollständig ins ZIP übernommen.

---

## 2. Getroffene Entscheidungen (Gesamtübersicht)

| Thema | Entscheidung |
|---|---|
| Aktivierung | Roter Knopf, **halten = sprechen**, GPIO17/GND |
| LLM | **Hybrid:** Groq Free (Haupt) → Ollama lokal (Fallback, z. B. `qwen3.5:0.8b`) |
| STT | Groq-Whisper (gratis) → Vosk (offline) |
| TTS | Piper (lokal, deutsch) → AUX |
| Sprache | Antworten in der Sprache der Frage (DE + etwas EN) |
| Antwortstil | **Ausführlich** (`ANSWER_STYLE=verbose`) |
| News | **Österreich:** ORF News, Der Standard, ORF Österreich (Tech-Feeds als Kommentar in `.env.example`) |
| Notizen | Google Keep (inoffiziell, `gkeepapi` – Risiken im README) |
| Teams | Lesen + Posten via Graph API (Azure-App + Device-Code-Login) |
| Kalender | Google Calendar, offizielle API, OAuth |
| Web-UI | Text-Chat + Halten-&-sprechen (Browser-Mic) + Vorlesen-Toggle |
| Mobile | Android-APK (WebView) **und** PWA |
| Kosten | 0 €/Monat, kein Abo; nur einmalige Hardware |

---

## 3. Recherche-Quellen (Stand Dez 2026)

- Free-LLM-Tiers: <https://klymentiev.com/blog/free-llm-api>,
  <https://aiforgeguide.com/free-llm-api-free-tier/>,
  <https://startupcredits.fyi/blog/free-llm-api/>
- Teams-Webhook-Retirement: <https://devblogs.microsoft.com/microsoft365dev/retirement-of-office-365-connectors-within-microsoft-teams/>,
  <https://learn.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/add-incoming-webhook>
- Google Keep (inoffiziell): <https://gkeepapi.readthedocs.io/en/latest/>
- LLM-Geschwindigkeiten Pi 4: <https://hussain-nazary.github.io/run-llm-raspberry-pi.html>,
  <https://itsfoss.com/testing-local-llms-without-gpu/>

---

## 4. Nächste Schritte (nach diesem Chat)

1. **Hardware besorgen:** USB-Mikrofon, roter Arcade-Taster, ggf. aktive AUX-Lautsprecher + Fan-Case
2. **RAM prüfen** auf dem Pi: `free -h` (bei 2 GB nur 0,5–1-B-Modell)
3. **Auf den Pi:** `scp -r rpi-voice-assistant pi@<ip>:/~/` → `./setup_pi.sh` → `.env` ausfüllen
   (min. `GROQ_API_KEY` von <https://console.groq.com>) → `./run.sh` → `http://<pi-ip>:8000`
4. **Knopf verdrahten:** GPIO17 (Pin 11) + GND (Pin 9)
5. **APK aufs Handy:** `android-app/rpi-voice-assistant.apk` → Pi-URL eingeben
   – oder PWA: Web-UI im Handy-Chrome → „App installieren"
6. Optional einrichten: Google Calendar (README §3b), Keep (§3c), Teams (§3d)

## 5. Wichtige Dateien

| Datei | Inhalt |
|---|---|
| `README.md` | Komplette Anleitung (Setup, Keys, Troubleshooting) |
| `.env.example` | Alle Konfigurationsvariablen |
| `android-app/rpi-voice-assistant.apk` | Fertige Android-App (61 KB) |
| `android-app/build_apk.sh` + `setup_sdk.sh` | APK neu bauen (SDK bei Bedarf) |
| `rpi-voice-assistant.zip` (Wurzel) | Historisches ZIP, inzwischen entpackt und entfernt |
| `../rpi-voice-chat-notes.md` (außerhalb) | Laufende Notizen dieses Chats |

---

## 6. Nachträglicher Ausbau im Repository

Nach dem ursprünglichen ZIP-Stand wurde das Projekt in die Repository-Wurzel entpackt; das eingebettete Git-Verzeichnis und der lokale Android-Signaturschlüssel wurden nicht übernommen. Die doppelte ZIP-Datei wurde entfernt, die `.env`-Vorlage bleibt ohne persönliche Schlüssel.

- Web-Oberfläche responsiv neu gestaltet; Statusanzeige, Vorschläge, Chat-Zurücksetzen, Vorlese-Schalter und bessere Fehlerbehandlung ergänzt.
- HTTP-Basic-Login optional über `WEB_USERNAME`/`WEB_PASSWORD`; API-Dokumentation im laufenden Server deaktiviert.
- Wetter (Open-Meteo, ohne Schlüssel) und Wikipedia-Suche als zusätzliche Werkzeuge ergänzt.
- GPIO-/Audio-Aufnahme auf `gpiozero`/`lgpio` vorbereitet, Aufnahmezeit begrenzt; stille Clips werden verworfen.
- Android-WebView um Runtime-Mikrofonberechtigung und Basic-Auth-Dialog ergänzt. Änderungen am Java-Code erfordern einen APK-Neubau; Web-UI-Änderungen werden direkt vom Pi ausgeliefert.
- Tests für Audio-Trimmen und TTS-Textaufteilung ergänzt.
- Neue Installationsanleitung: `README.md`.
- Auf Wunsch WebUntis nur-lesend ergänzt: Stundenplan und Vertretungen per direkter WebUntis-Anmeldung; Microsoft-SSO ist nicht automatisch unterstützt. Die Schulkennung/der Host werden über `.env` konfiguriert; Zugangsdaten wurden nicht im Chat angefordert.
