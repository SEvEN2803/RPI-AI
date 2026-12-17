# Pi Assistent

Ein deutschsprachiger Sprach- und Chat-Assistent für den **Raspberry Pi 4**. Der Pi stellt die Web-Oberfläche im Heimnetz bereit; du öffnest sie auf Handy oder Computer. Der physische Taster ist als „halten = sprechen“ gedacht.

**Funktionen:** Groq-Chat und Whisper-Spracherkennung, lokaler Ollama-/Vosk-Fallback, Piper-/espeak-Sprachausgabe, GPIO-Taster, Web-App/PWA, Google Kalender, RSS-News, Google Keep, Microsoft Teams, Wetter und Wikipedia.

> **Wichtig:** Dieses Repository enthält eine Vorlage `.env.example`, aber absichtlich keine persönliche `.env` mit Schlüsseln. Das Setup legt sie lokal auf dem Pi an. Schlüssel und Tokens niemals in GitHub oder in den Chat kopieren.

## Schnellzugriff: offizielle Links

- [Raspberry Pi Imager herunterladen](https://www.raspberrypi.com/software/)
- [Raspberry Pi OS](https://www.raspberrypi.com/software/operating-systems/)
- [Dieses GitHub-Repository](https://github.com/SEvEN2803/RPI-AI)
- [Groq API Keys](https://console.groq.com/keys)
- [Google Cloud Console – Kalender-API](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com)
- [Azure Portal – Teams-App-Registrierung](https://portal.azure.com/)
- [gkeepapi-Dokumentation (inoffizielle Keep-API)](https://gkeepapi.readthedocs.io/)
- [Open-Meteo](https://open-meteo.com/) · [Wikipedia](https://de.wikipedia.org/)

## 1. Raspberry Pi vorbereiten

### Empfohlenes System

Installiere über den Raspberry Pi Imager **Raspberry Pi OS Lite (64-bit)** auf eine microSD-Karte. Aktiviere in den Imager-Einstellungen WLAN, SSH und einen Benutzer, bevor du die Karte schreibst. Verwende eine aktuelle stabile 64-Bit-Version; die Projektanleitung wurde ursprünglich für Raspberry Pi OS 64-bit / Bookworm geschrieben.

Verbinde dich danach per SSH oder mit Tastatur und Bildschirm und aktualisiere das System:

```bash
sudo apt update
sudo apt full-upgrade -y
sudo apt install -y git unzip
sudo reboot
```

Für Österreich die Systemzeitzone auf Wien setzen (sonst die eigene Zeitzone verwenden):

```bash
sudo timedatectl set-timezone Europe/Vienna
```

Nach dem Neustart prüfen:

```bash
uname -m       # aarch64 ist das erwartete 64-Bit-System
free -h         # RAM prüfen
hostname -I     # lokale IP-Adresse notieren
timedatectl    # Zeitzone kontrollieren
```

### Projekt auf den Pi kopieren

Am einfachsten per Git (GitHub-Zugriff erforderlich):

```bash
cd ~
git clone https://github.com/SEvEN2803/RPI-AI.git pi-assistant
cd ~/pi-assistant
```

Alternativ auf GitHub **Code → Download ZIP** wählen und die heruntergeladene ZIP auf dem Pi entpacken. Falls GitHub das Repository nur nach Anmeldung zeigt, verwende deinen normalen GitHub-Zugang auf dem Pi; Zugangsdaten oder Tokens nicht in Befehle hier im Chat einfügen.

## 2. Installieren und konfigurieren

Das Setup installiert Systempakete, Python-Abhängigkeiten, GPIO-Unterstützung und optionale Sprachmodelle. Es benötigt Internet und kann mehrere Minuten dauern:

```bash
chmod +x setup_pi.sh run.sh
./setup_pi.sh
```

**Nicht mit `sudo` starten.** Das Skript fragt bei Systempaketen selbst nach `sudo`. Es prüft auch, dass ein 64-Bit-System verwendet wird. Wenn der optionale Ollama-Fallback gleich mitinstalliert werden soll:

```bash
./setup_pi.sh --with-ollama
```

Danach wird `.env` aus `.env.example` erstellt. Trage die Einstellungen auf dem Pi ein:

```bash
nano .env
```

### Für den ersten Start: Groq

Erstelle einen Schlüssel bei [Groq API Keys](https://console.groq.com/keys) und setze in `.env`:

```dotenv
GROQ_API_KEY=dein_groq_schluessel
```

Der Schlüssel wird für Cloud-Chat und Whisper-Spracherkennung verwendet. Groq ist ein externer Cloud-Dienst: Audio/Text werden dorthin übertragen, wenn du Groq verwendest. Für einen rein lokalen Betrieb muss Groq leer bleiben, Ollama eingerichtet und das Vosk-Modell installiert sein; die Antworten können dann deutlich langsamer sein.

### Web-Login aktivieren (empfohlen)

Der Webserver ist im Heimnetz erreichbar. Schütze ihn mindestens mit einem eigenen Login:

```dotenv
WEB_USERNAME=pi
WEB_PASSWORD=hier-ein-langes-eigenes-passwort-eintragen
```

Beide Werte müssen gesetzt sein. Ein zufälliges Passwort lässt sich lokal auf dem Pi erzeugen:

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(24))'
```

Kopiere die Ausgabe direkt in `.env`. Der Login ist HTTP Basic Auth. **Keine Portweiterleitung am Router einrichten und den Server nicht ungeschützt ins Internet stellen.** Falls der Login leer bleibt, erscheint beim Start eine Warnung.

### Optional: Wetter-Ort

Wetter funktioniert über Open-Meteo ohne API-Schlüssel. Setze optional einen Standardort:

```dotenv
WEATHER_LOCATION=Vienna
WEATHER_TIMEZONE=Europe/Vienna
```

Wenn kein Standardort eingetragen ist, frag im Chat z. B. „Wie ist das Wetter in Graz?“

## 3. Starten und öffnen

Zum Testen im Vordergrund:

```bash
./run.sh
```

Finde die lokale Pi-Adresse mit `hostname -I`. Öffne im selben WLAN auf dem Handy oder Computer:

```text
http://<PI-IP>:8000
```

Beispiel: `http://192.168.1.20:8000`. Bei aktivem Web-Login fragt der Browser nach Benutzername und Passwort. Teste zunächst eine Textfrage und danach eine Nachricht wie „Was ist heute in Wien los?“.

Der Dienst wird bei der Einrichtung für den automatischen Start vorbereitet. Für den Autostart:

```bash
sudo systemctl start voice-assistant
sudo systemctl status voice-assistant
```

Logs ansehen:

```bash
journalctl -u voice-assistant -f
```

Stoppen oder neu starten:

```bash
sudo systemctl stop voice-assistant
sudo systemctl restart voice-assistant
```

## 4. Mikrofon, Lautsprecher und roter Taster

- **Mikrofon:** USB-Mikrofon anstecken und mit `arecord -l` prüfen. Über den physischen GPIO-Taster wird direkt am Pi aufgenommen.
- **Lautsprecher:** aktive Lautsprecher am 3,5-mm-AUX-Ausgang des Pi anschließen. Falls stumm: `sudo raspi-config` → *System Options → Audio* und analogen Ausgang wählen.
- **Taster:** bei ausgeschaltetem Pi einen einfachen, normalerweise offenen Zweipol-Taster anschließen:

| Taster | Raspberry Pi, 40-Pin-Header |
|---|---|
| Kontakt A | GPIO17, **Pin 11** |
| Kontakt B | GND, **Pin 9** |

Kein externer Widerstand nötig; der Eingang nutzt den internen Pull-up. **Niemals 5 V an GPIO17 anschließen.** In `.env` lässt sich der Pin mit `GPIO_PIN` ändern. `MAX_RECORD_SEC` begrenzt die Aufnahmezeit.

> Das Mikrofon im Webbrowser benötigt in vielen Browsern eine sichere HTTPS-Verbindung. Die einfache LAN-Adresse `http://<PI-IP>:8000` ist dafür nicht überall ausreichend. Für den verlässlichen Sprachbetrieb nutze zunächst den GPIO-Taster; Textchat funktioniert über HTTP im Heimnetz.

## 5. Verfügbare Verbindungen

### Bereits ohne persönliche API-Schlüssel nutzbar

- **RSS-News:** ORF und Der Standard. Feeds in `.env` über `NEWS_FEEDS` anpassen.
- **Wetter:** Open-Meteo, kostenlos ohne Schlüssel; Ort in der Frage oder über `WEATHER_LOCATION`.
- **Wissen:** Kurzsuche in der deutschsprachigen Wikipedia.

Diese Dienste benötigen eine Internetverbindung und erhalten die jeweilige Anfrage (zum Beispiel Suchbegriff oder Wetter-Ort).

### Google Kalender (optional)

1. In der [Google Cloud Console](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com) die **Google Calendar API** aktivieren.
2. Unter *APIs & Services → Credentials* einen OAuth-Client vom Typ **Desktop app** erstellen und die JSON-Datei sicher speichern.
3. Auf einem Computer mit Browser eine Projektkopie öffnen, dort die JSON-Datei als `credentials/client_secret.json` ablegen und das Token-Skript ausführen:
   ```bash
   python3 -m pip install google-auth-oauthlib google-api-python-client
   python3 scripts/get_google_token.py
   ```
4. Auf dem Pi den Zielordner anlegen und beide Dateien sicher übertragen (Benutzername und IP anpassen):
   ```bash
   mkdir -p ~/pi-assistant/credentials
   # auf dem Computer mit dem Browser, im Projektordner:
   scp credentials/client_secret.json credentials/token.json <benutzer>@<PI-IP>:~/pi-assistant/credentials/
   ```
   Beide Dateien sind persönliche Zugangsdaten und gehören nicht ins GitHub-Repository.

### WebUntis (optional, Stundenplan und Vertretungen)

Für deine Schule lautet der WebUntis-Server `https://grg21oe.webuntis.com`, die Schulkennung `grg21oe`. Ergänze in der lokalen `.env`:

```dotenv
WEBUNTIS_SERVER=https://grg21oe.webuntis.com
WEBUNTIS_SCHOOL=grg21oe
WEBUNTIS_USERNAME=DEIN_DIREKTER_WEBUNTIS_BENUTZERNAME
WEBUNTIS_PASSWORD=DEIN_DIREKTES_WEBUNTIS_PASSWORT
```

Setze `WEBUNTIS_USERNAME` und `WEBUNTIS_PASSWORD` nur dann, wenn du dich mit genau diesen Daten direkt bei WebUntis anmelden kannst. Bei Passwörtern mit `#` oder Leerzeichen den Wert in `.env` in Anführungszeichen setzen.

Nutze nur ein **direktes WebUntis-Passwort**, falls dein Konto eines hat. Die Microsoft-Schaltfläche ist ein Single-Sign-on-Verfahren und wird von der einfachen JSON-RPC-Anmeldung nicht automatisch übernommen. Wenn das Passwort nur für Microsoft gilt oder die Schule den API-Zugriff abgeschaltet hat, kann der Login fehlschlagen. In dem Fall nicht versuchen, das Microsoft-Passwort in andere Felder einzutragen; wir müssten eine von der Schule zugelassene SSO-/API-Variante prüfen.

Nach dem Einrichten den Dienst neu starten. Du kannst dann z. B. fragen „Was habe ich heute für Stunden?“, „Wie sieht mein Stundenplan morgen aus?“ oder „Welche Vertretungen gibt es?“. Die Integration ist **nur lesend** und nutzt die inoffizielle Bibliothek `webuntis`; Stundenplan- und Kontodaten werden an den WebUntis-Server deiner Schule gesendet. Zugangsdaten bleiben lokal in `.env` und werden nicht an das Sprachmodell weitergereicht.

Falls WebUntis beim ersten Versuch ablehnt, prüfe den direkten WebUntis-Login im Browser und frage gegebenenfalls die Schule, ob sie den API-/JSON-RPC-Zugang aktiviert hat. Keine Passwörter oder Tokens in GitHub/Chat posten.

### Google Keep (optional, mit Vorsicht)

Keep besitzt keine offizielle Privat-API. `gkeepapi` verwendet einen Master-Token mit weitreichendem Kontozugriff. Das kann jederzeit brechen und ist weniger sicher als eine offizielle Integration. Nur einrichten, wenn dir dieses Risiko bewusst ist; Details stehen in der [gkeepapi-Dokumentation](https://gkeepapi.readthedocs.io/). Zugangsdaten kommen in `.env` (`KEEP_EMAIL`, `KEEP_MASTER_TOKEN`), nicht in Git.

### Microsoft Teams (optional)

1. Im [Azure Portal](https://portal.azure.com/) unter *App registrations → New registration* eine Anwendung registrieren. Wähle den Kontotyp passend zu deinem privaten oder Firmenkonto. Der Gerätecode-Flow benötigt eine öffentliche Client-Anwendung; aktiviere bei Bedarf unter *Authentication* **Allow public client flows**.
2. Unter *API permissions → Microsoft Graph → Delegated permissions* diese Berechtigungen hinzufügen:
   - `Team.ReadBasic.All`
   - `Channel.ReadBasic.All`
   - `ChannelMessage.Read.All`
   - `ChannelMessage.Send`
   - `offline_access`
3. Die **Application (client) ID** in `.env` als `AZURE_CLIENT_ID` eintragen. Bei Organisationskonten muss ein Administrator die Zustimmung eventuell erteilen.
4. Gerätecode-Login am Pi starten:
   ```bash
   ./venv/bin/python -m app.tools.teams_tool --login
   ```
   Den angezeigten Code auf der Microsoft-Anmeldeseite eingeben. Der Token liegt danach unter `credentials/teams_token.json`.
5. Teams und Kanäle werden per Namen aufgelöst. Optional kannst du feste IDs über `TEAMS_TEAM_ID` und `TEAMS_CHANNEL_ID` in `.env` setzen.

Die genaue Freigabe hängt vom Microsoft-Kontotyp und den Richtlinien deiner Organisation ab. Siehe auch [Microsoft Graph-Berechtigungsreferenz](https://learn.microsoft.com/graph/permissions-reference).

## 6. Android-App und PWA

Die Web-Oberfläche ist responsiv und kann als Web-App verwendet werden. Öffne die Pi-Adresse im Handy-Browser. Für PWA-Installation und Browser-Mikrofon verlangen Browser in der Regel HTTPS oder einen als sicher anerkannten Ursprung.

Im Ordner `android-app/` liegt ein WebView-APK-Build. Die vorhandene APK ist noch der vorherige Debug-Build. Die Java-Quelle unterstützt jetzt den Web-Login und fragt bei Bedarf die Android-Mikrofonberechtigung an. Für diese Änderungen muss die APK neu gebaut und anschließend auf dem Handy installiert werden:

```bash
cd android-app
./setup_sdk.sh       # Android SDK laden (nur zum Bauen erforderlich)
./build_apk.sh
```

Die APK ist für privates Sideloading gedacht, nicht für den Play Store. Der Signaturschlüssel bleibt lokal (`android-app/debug.keystore`, ignoriert von Git) und sollte nicht geteilt werden. Auch mit Mikrofonberechtigung kann der Browser/WebView bei unverschlüsseltem HTTP die Aufnahme blockieren.

## 7. Wichtige Einstellungen

| Variable | Zweck | Standard |
|---|---|---|
| `GROQ_API_KEY` | Cloud-LLM und Whisper | leer |
| `GROQ_LLM_MODEL` | Groq-Chatmodell | `openai/gpt-oss-120b` |
| `OLLAMA_URL` / `OLLAMA_MODEL` | lokaler LLM-Fallback | `http://127.0.0.1:11434` / `qwen3.5:0.8b` |
| `PIPER_MODEL` | lokale deutsche Piper-Stimme | `models/de_DE-thorsten-medium.onnx` |
| `BUTTON_ENABLED` / `GPIO_PIN` | GPIO-Taster | `true` / `17` |
| `MAX_RECORD_SEC` | maximale Taster-Aufnahmedauer | `60` |
| `WEB_USERNAME` / `WEB_PASSWORD` | optionaler Web-Login | leer (Login aus) |
| `NEWS_FEEDS` | RSS-Feeds, kommasepariert | ORF, Der Standard |
| `WEATHER_LOCATION` | Standardort für Wetter | leer |
| `WEBUNTIS_SERVER` / `WEBUNTIS_SCHOOL` | WebUntis-Server und Schulkennung | GRG21 OE-Beispiel in `.env.example` |
| `WEBUNTIS_USERNAME` / `WEBUNTIS_PASSWORD` | direkter WebUntis-Login (nicht Microsoft-SSO) | leer |
| `ANSWER_STYLE` | `verbose` oder `short` | `verbose` |

## 8. Fehlerbehebung

| Problem | Was prüfen |
|---|---|
| Setup meldet kein 64-Bit-System | In Raspberry Pi Imager Raspberry Pi OS **64-bit** neu installieren. |
| Web-App nicht erreichbar | `hostname -I`, WLAN, `sudo systemctl status voice-assistant`, Port 8000 und Pi-Firewall prüfen. |
| Groq-Antwort fehlt | `.env`-Schlüssel prüfen; danach `sudo systemctl restart voice-assistant`. |
| Browser-Mikrofon nicht verfügbar | HTTPS-Vorgabe des Browsers; vorerst physischen GPIO-Taster nutzen. |
| GPIO-Taster nicht erkannt | Pi 4 prüfen, Taster an Pins 11/9, `BUTTON_ENABLED=true`, Logs prüfen; Setup installiert gpiozero/lgpio. |
| Kein Ton | `PIPER`/`espeak-ng`-Status in der Web-App, Lautsprecher und Pi-Audioausgang prüfen. |
| Google/Teams geht nicht | OAuth-Dateien/Berechtigungen und `credentials/` prüfen; Tokens nicht veröffentlichen. |
| WebUntis lehnt Anmeldung ab | Direkten WebUntis-Login (nicht nur Microsoft-SSO) prüfen; API-Zugriff kann von der Schule gesperrt sein. |
| RAM knapp | `free -h`; lokale Modelle sind optional und beanspruchen RAM/CPU. |

## 9. Projektstruktur

```text
app/                 FastAPI, Chat-Pipeline, Audio, STT/TTS und Integrationen
app/tools/           Kalender, News, Keep, Teams, Wetter und Wikipedia
web/                 Responsive Web-App, Styles, Icons und PWA-Service-Worker
android-app/         Android-WebView-Wrapper und Build-Skripte
scripts/             Hilfsskripte, u. a. Google-OAuth
systemd/             Autostart-Dienst
setup_pi.sh          Erstinstallation auf Raspberry Pi OS 64-bit
.env.example         Konfigurationsvorlage ohne persönliche Schlüssel
CHAT-PROTOKOLL.md    Übernommene Projektentscheidungen und Verlauf
```

## Tests lokal ausführen

Nach der Installation der Abhängigkeiten:

```bash
./venv/bin/python -m unittest discover -s tests -v
```

Die Tests prüfen unter anderem das Abschneiden stiller Audio-Ränder und die Aufteilung langer TTS-Antworten. Für reine Syntax-/Frontend-Prüfungen:

```bash
./venv/bin/python -m compileall -q app config.py scripts tests
node --check web/app.js
```

## Datenschutz und Betrieb

- Groq überträgt Sprachaufnahme und Chattext an einen Cloud-Anbieter.
- Open-Meteo und Wikipedia erhalten Wetter-Ort bzw. Suchbegriff; RSS-Feeds werden direkt abgerufen.
- Keep verwendet eine inoffizielle API; ihr Master-Token ist besonders sensibel.
- `.env`, `credentials/`, `android-app/debug.keystore` und lokale Modelle werden nicht versioniert.
- Web-Login einschalten, nur im vertrauenswürdigen Heimnetz betreiben und **keinen Router-Port ins Internet weiterleiten**.
