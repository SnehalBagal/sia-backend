import os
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
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
    if not all([client_id, client_secret, REDIRECT_URI]):
        raise RuntimeError("Google OAuth environment variables are missing")
    config = {"web": {
        "client_id": client_id, "client_secret": client_secret,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": [REDIRECT_URI],
    }}
    return Flow.from_client_config(config, scopes=SCOPES, state=state,
                                   redirect_uri=REDIRECT_URI)


def get_authorization_url():
    global _pending_state, _pending_code_verifier
    flow = create_oauth_flow()
    url, _pending_state = flow.authorization_url(
        access_type="offline", include_granted_scopes="true", prompt="consent")
    _pending_code_verifier = flow.code_verifier
    return url


def complete_oauth(code, state):
    global _pending_state, _pending_code_verifier
    if not _pending_state or state != _pending_state:
        raise ValueError("Invalid OAuth state")
    if not _pending_code_verifier:
        raise ValueError("Missing OAuth code verifier")
    flow = create_oauth_flow(state=state)
    flow.code_verifier = _pending_code_verifier
    flow.fetch_token(code=code)
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        f.write(flow.credentials.to_json())
    _pending_state = None
    _pending_code_verifier = None
    return True


def get_drive_service():
    if not FOLDER_ID:
        raise RuntimeError("GOOGLE_DRIVE_FOLDER_ID is not configured")
    if not os.path.exists(TOKEN_FILE):
        raise RuntimeError("Google Drive authorization required")
    creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    if not creds.valid:
        raise RuntimeError("Google Drive authorization expired; reconnect Drive")
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def upload_file(file_path):
    service = get_drive_service()
    metadata = {"name": os.path.basename(file_path), "parents": [FOLDER_ID]}
    media = MediaFileUpload(file_path, resumable=True)
    return service.files().create(
        body=metadata, media_body=media, fields="id,name,mimeType,size"
    ).execute()


def download_file(file_id, destination):
    service = get_drive_service()
    request = service.files().get_media(fileId=file_id)
    with open(destination, "wb") as f:
        downloader = MediaIoBaseDownload(f, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
    return destination


def delete_file(file_id):
    get_drive_service().files().delete(fileId=file_id).execute()
    return True
