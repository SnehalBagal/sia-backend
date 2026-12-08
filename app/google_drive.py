
import os
import json

from dotenv import load_dotenv
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/drive"]

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TOKEN_FILE = os.path.join(BASE_DIR, "google_token.json")

FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID")

REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI")

_pending_state = None
_pending_code_verifier = None


def create_oauth_flow(state=None):
    print("GOOGLE OAUTH CLIENT ID:", repr(os.getenv("GOOGLE_OAUTH_CLIENT_ID")))

    client_config = {
        "web": {
            "client_id": os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
            "client_secret": os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [REDIRECT_URI]
        }
    }
    

    return Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        state=state,
        redirect_uri=REDIRECT_URI
    )


def get_authorization_url():

    global _pending_state, _pending_code_verifier

    flow = create_oauth_flow()

    authorization_url, _pending_state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    _pending_code_verifier = flow.code_verifier

    return authorization_url


def complete_oauth(code, state):

    global _pending_state, _pending_code_verifier

    if not _pending_state or state != _pending_state:
        raise ValueError("Invalid OAuth state")

    if not _pending_code_verifier:
        raise ValueError("Missing OAuth code verifier")

    flow = create_oauth_flow(state=state)

    flow.code_verifier = _pending_code_verifier

    flow.fetch_token(code=code)

    credentials = flow.credentials

    with open(TOKEN_FILE, "w", encoding="utf-8") as file:
        file.write(credentials.to_json())

    _pending_state = None
    _pending_code_verifier = None

    return True


def get_drive_service():

    if not os.path.exists(TOKEN_FILE):
        raise RuntimeError("Google Drive authorization required")

    credentials = Credentials.from_authorized_user_file(
        TOKEN_FILE,
        SCOPES
    )

    if credentials.expired and credentials.refresh_token:

        credentials.refresh(Request())

        with open(TOKEN_FILE, "w", encoding="utf-8") as file:
            file.write(credentials.to_json())

    if not credentials.valid:
        raise RuntimeError("Google Drive authorization expired")

    return build("drive", "v3", credentials=credentials)


def upload_file(file_path):

    service = get_drive_service()

    metadata = {
        "name": os.path.basename(file_path),
        "parents": [FOLDER_ID]
    }

    media = MediaFileUpload(file_path, resumable=True)

    result = service.files().create(
        body=metadata,
        media_body=media,
        fields="id,name"
    ).execute()

    return result


def download_file(file_id, destination):

    service = get_drive_service()

    request = service.files().get_media(fileId=file_id)

    with open(destination, "wb") as file:

        downloader = MediaIoBaseDownload(file, request)

        done = False

        while not done:
            _, done = downloader.next_chunk()

    return destination
