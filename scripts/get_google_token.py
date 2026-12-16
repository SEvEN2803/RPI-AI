"""Google-Kalender OAuth-Token holen – auf einem Rechner MIT Browser ausführen.

1. Google Cloud Console → APIs & Services → Credentials →
   OAuth client ID → Typ "Desktop app" herunterladen.
2. Als credentials/client_secret.json speichern (im Projekt-Root oder Pfad
   aus GOOGLE_CREDENTIALS_FILE in der .env).
3. Dieses Skript ausführen:  python scripts/get_google_token.py
4. credentials/token.json auf den Pi in den credentials/-Ordner kopieren.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import CFG  # noqa: E402  (lädt .env)

SCOPES = ["https://www.googleapis.com/auth/calendar"]


def main() -> None:
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        sys.exit("Fehlt: pip install google-auth-oauthlib google-api-python-client")

    cred = Path(CFG["google_credentials_file"])
    if not cred.exists():
        sys.exit(
            f"Client-Secret fehlt: {cred}\n"
            "Google Cloud Console → APIs & Services → Credentials → "
            "OAuth client ID (Desktop app) erstellen und herunterladen."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(cred), SCOPES)
    creds = flow.run_local_server(port=0, open_browser=True)
    out = Path(CFG["google_token_file"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(creds.to_json())
    print(f"\nToken gespeichert: {out}")
    print("Jetzt den ganzen credentials/-Ordner auf den Pi kopieren.")


if __name__ == "__main__":
    main()
