import json

from src.property_support import InfraiClient, InspectionReminder, MaintenanceRequest, TenantDocument, start_session


class FakeClient(InfraiClient):
    def __init__(self):
        self.calls = []

    def create_channel(self, channel):
        self.calls.append(("create", channel))
        return {}

    def issue_token(self, client_id, channel):
        self.calls.append(("token", client_id, channel))
        return {"token": "browser-token"}

    def publish(self, channel, event, data, account_id):
        self.calls.append(("publish", channel, event, data, account_id))
        return {}


def test_session_publishes_the_three_property_contexts():
    client = FakeClient()
    result = start_session(client, MaintenanceRequest("p-7", "t-3", "No heat", "urgent"), TenantDocument("lease", "verified"), InspectionReminder("2026-12-01", "annual"))
    publish = next(call for call in client.calls if call[0] == "publish")
    assert result["client_token"]["token"] == "browser-token"
    assert publish[2] == "maintenance.requested"
    assert publish[3]["request"]["urgency"] == "urgent"
    assert publish[3]["document"]["status"] == "verified"
    assert publish[3]["reminder"]["inspection_date"] == "2026-12-01"
