import base64
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from app.models.models import GmailAccount
from config.settings import settings


class GmailService:
    def __init__(self):
        self.client_id = settings.GOOGLE_CLIENT_ID
        self.client_secret = settings.GOOGLE_CLIENT_SECRET
        self.redirect_uri = settings.GOOGLE_REDIRECT_URI
        self.scopes = [
            "https://www.googleapis.com/auth/userinfo.email",
            "openid",
            "https://www.googleapis.com/auth/gmail.modify",
            "https://www.googleapis.com/auth/gmail.readonly",
        ]

    def get_authorization_url(self) -> str:
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri],
                }
            },
            scopes=self.scopes,
            redirect_uri=self.redirect_uri,
        )
        authorization_url, _ = flow.authorization_url(
            access_type="offline", include_granted_scopes="true", prompt="consent"
        )
        return authorization_url

    def exchange_code_for_tokens(self, code: str, db: Session) -> dict[str, Any]:
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri],
                }
            },
            scopes=self.scopes,
            redirect_uri=self.redirect_uri,
        )

        flow.fetch_token(code=code)
        credentials = flow.credentials

        service = build("gmail", "v1", credentials=credentials)
        profile = service.users().getProfile(userId="me").execute()
        email = profile["emailAddress"]

        account = db.query(GmailAccount).filter(GmailAccount.email == email).first()
        if account:
            account.access_token = credentials.token
            account.refresh_token = credentials.refresh_token
            account.token_expires_at = credentials.expiry
            account.is_active = True
        else:
            account = GmailAccount(
                email=email,
                access_token=credentials.token,
                refresh_token=credentials.refresh_token,
                token_expires_at=credentials.expiry,
                is_active=True,
            )
            db.add(account)

        db.commit()
        db.refresh(account)

        return {"email": email, "account_id": account.id}

    def get_credentials(self, account: GmailAccount) -> Credentials | None:
        if not account.refresh_token:
            return None

        credentials = Credentials(
            token=account.access_token,
            refresh_token=account.refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=self.client_id,
            client_secret=self.client_secret,
            scopes=self.scopes,
        )

        if credentials.expired:
            credentials.refresh(Request())
            account.access_token = credentials.token
            account.token_expires_at = credentials.expiry

        return credentials

    def get_unread_emails(self, account: GmailAccount, db: Session) -> list[dict[str, Any]]:
        credentials = self.get_credentials(account)
        if not credentials:
            return []

        service = build("gmail", "v1", credentials=credentials)

        refund_filter = "Test Refund Request for Order"  # Test refund filter, we can change with any keywords later
        results = service.users().messages().list(userId="me", q=f"is:unread {refund_filter}", maxResults=4).execute()

        messages = results.get("messages", [])
        email_data = []

        for message in messages:
            msg = service.users().messages().get(userId="me", id=message["id"], format="full").execute()

            email_data.append(self._parse_message(msg))

        return email_data

    def _parse_message(self, message: dict[str, Any]) -> dict[str, Any]:
        headers = message["payload"].get("headers", [])
        subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
        sender = next((h["value"] for h in headers if h["name"] == "From"), "")
        date = next((h["value"] for h in headers if h["name"] == "Date"), "")

        body = self._get_message_body(message["payload"])

        return {
            "id": message["id"],
            "thread_id": message["threadId"],
            "subject": subject,
            "from": sender,
            "date": date,
            "body": body,
            "snippet": message.get("snippet", ""),
        }

    def _get_message_body(self, payload: dict[str, Any]) -> str:
        body = ""

        if "parts" in payload:
            for part in payload["parts"]:
                if part["mimeType"] == "text/plain":
                    data = part["body"]["data"]
                    body = base64.urlsafe_b64decode(data).decode("utf-8")
                    break
        elif payload["mimeType"] == "text/plain":
            data = payload["body"]["data"]
            body = base64.urlsafe_b64decode(data).decode("utf-8")

        return body

    def send_reply(
        self, account: GmailAccount, thread_id: str, to_email: str, subject: str, body: str, db: Session
    ) -> bool:
        credentials = self.get_credentials(account)
        if not credentials:
            return False

        service = build("gmail", "v1", credentials=credentials)

        message = f"""To: {to_email}
Subject: Re: {subject}
In-Reply-To: <{thread_id}>
References: <{thread_id}>

{body}
"""

        raw_message = base64.urlsafe_b64encode(message.encode()).decode()

        try:
            service.users().messages().send(userId="me", body={"raw": raw_message, "threadId": thread_id}).execute()
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False

    def mark_as_read(self, account: GmailAccount, message_id: str, db: Session) -> bool:
        credentials = self.get_credentials(account)
        if not credentials:
            return False

        service = build("gmail", "v1", credentials=credentials)

        try:
            service.users().messages().modify(userId="me", id=message_id, body={"removeLabelIds": ["UNREAD"]}).execute()
            return True
        except Exception as e:
            print(f"Error marking email as read: {e}")
            return False
