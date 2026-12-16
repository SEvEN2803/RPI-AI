# 📱 Android-App (APK) für den Pi Sprachassistenten

WebView-Wrapper-App, die die Web-UI des Pi als native Android-App zeigt.
Mindestens **Android 7.0 (API 24)**, Ziel **Android 14 (API 34)**, ~61 KB.

## Installation (sideload)

APK: `rpi-voice-assistant.apk` in diesem Ordner (~61 KB). Aufs Handy kopieren, z. B.:

1. ```bash
   adb install rpi-voice-assistant.apk
   # oder APK-Datei per USB/Dateimanager/Nextcloud aufs Handy → öffnen
   ```
2. Beim ersten Start die **Pi-Adresse** eingeben:
   `http://<pi-ip>:8000` (z. B. `http://192.168.1.20:8000`)
   → Pi muss im selben WLAN laufen (`./run.sh` bzw. systemd-Dienst).
3. Android fragt evtl. nach „Installation aus unbekannten Quellen" – erlauben.

**Menü:** *Server ändern* (andere IP/Port), *Neu laden*.
Zurück-Taste navigiert innerhalb der Web-UI. Für den Web-Login und die native
Mikrofonberechtigung muss die APK aus dem aktuellen Java-Quellcode neu gebaut
werden; die bereits mitgelieferte APK stammt aus dem vorherigen Build.

> Die App ist mit einem **Debug-Signaturschlüssel** signiert (Standard bei
> Eigenbau). Für den Eigenbrauch völlig ausreichend – für den Play Store
> bräuchte man ein eigenes Signaturzertifikat.

## APK selbst bauen

Voraussetzung: JDK (javac/keytool) + Android SDK. Das SDK wiegt ~700 MB und
wird **nur zum Bauen** gebraucht – die fertige APK liegt statisch bei.

```bash
./setup_sdk.sh     # SDK einmalig laden (~700 MB, ~1–2 Min)
./build_apk.sh     # → rpi-voice-assistant.apk (im android-app/-Ordner)

# Nach dem Bauen Speicher zurückholen (APK bleibt erhalten):
rm -rf ~/android-sdk ~/.android
```

Ohne SDK meldet `build_apk.sh` freundlich, was fehlt.

`build_apk.sh` baut ohne Gradle: `aapt2` (Ressourcen) → `javac` → `d8` (DEX) →
`zipalign` → `apksigner`. Das spart hunderte MB an Maven-/Gradle-Downloads.

## Architektur

```
src/main/
├── AndroidManifest.xml          # INTERNET, cleartext-http (Pi im LAN), Launcher
├── java/at/rpivoice/assistant/
│   └── MainActivity.java        # WebView + Server-Dialog + Menü + Zurück-Navigation
└── res/
    ├── values/strings.xml
    └── mipmap-*/ic_launcher.png # Icon (roter Knopf + Mikrofon)
```

Die App speichert die Server-URL in `SharedPreferences` und lädt sie beim
nächsten Start automatisch. JavaScript/DOM-Storage sind aktiviert. Die Quelle
fordert die Android-Mikrofonberechtigung bei Bedarf an und zeigt den Login-Dialog
für den optionalen Web-Benutzernamen samt Passwort.

**Hinweis:** Mikrofonaufnahme über `getUserMedia` kann auch nach der Android-
Berechtigung eine HTTPS-Verbindung benötigen. Der physische GPIO-Taster bleibt
die robuste Sprachoption im privaten Heimnetz. Die bestehende APK wird beim
Ändern der Java-Quelle nicht automatisch aktualisiert – für neue native
Berechtigungen die APK neu bauen.
