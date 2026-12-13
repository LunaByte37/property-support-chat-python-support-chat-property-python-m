"""Small property-support workflow using one Infrai credential."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected ({code})")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc/v1") -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode()
        request = Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=15) as response:
                    status, raw = response.status, response.read()
            except HTTPError as error:
                status, raw = error.code, error.read()
            except URLError as error:
                if attempt == 2:
                    raise RuntimeError(f"Infrai transport error: {error.reason}") from error
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status == 429 and attempt < 2:
                time.sleep(2**attempt)
                continue
            if status >= 500 and attempt < 2:
                time.sleep(2**attempt)
                continue
            return envelope.get("data", {})
        raise RuntimeError("Infrai request did not complete")

    def create_channel(self, channel: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/channel/create", {"channel": channel, "type": "public", "vendor": "tencent_im"})

    def issue_token(self, client_id: str, channel: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/token/issue", {"client_id": client_id, "channels": [channel], "capabilities": ["publish"], "ttl_seconds": 900})

    def publish(self, channel: str, event: str, data: dict[str, Any], account_id: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/publish", {"channel": channel, "event": event, "data": data, "account_id": account_id})

    def send_email(self, to: str, subject: str, body: str) -> dict[str, Any]:
        return self.request("POST", "/email/send", {"to": to, "subject": subject, "body": body})


@dataclass(frozen=True)
class MaintenanceRequest:
    property_id: str
    tenant_id: str
    description: str
    urgency: str = "normal"


@dataclass(frozen=True)
class TenantDocument:
    document_type: str
    status: str


@dataclass(frozen=True)
class InspectionReminder:
    inspection_date: str
    label: str


@dataclass(frozen=True)
class SupportSession:
    channel: str
    request: MaintenanceRequest
    document: TenantDocument
    reminder: InspectionReminder


def start_session(client: InfraiClient, request: MaintenanceRequest, document: TenantDocument, reminder: InspectionReminder) -> dict[str, Any]:
    """Make the support state visible to the chat client and property team."""
    channel = f"property-{request.property_id}-{uuid.uuid4().hex[:8]}"
    client.create_channel(channel)
    token = client.issue_token(f"tenant-{request.tenant_id}", channel)
    client.publish(channel, "maintenance.requested", {"request": request.__dict__, "document": document.__dict__, "reminder": reminder.__dict__}, request.property_id)
    return {"channel": channel, "client_token": token}


def close_session(client: InfraiClient, session: SupportSession, transcript: str, staff_email: str) -> str:
    client.send_email(staff_email, f"Support transcript for {session.request.property_id}", transcript)
    return "transcript emailed"


def main() -> None:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise SystemExit("Set INFRAI_API_KEY before running this example")
    client = InfraiClient(key, base_url="https://api.infrai.cc/v1")
    result = start_session(client, MaintenanceRequest("building-17", "tenant-42", "Kitchen sink is leaking"), TenantDocument("lease", "verified"), InspectionReminder("2026-11-12", "annual inspection"))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
