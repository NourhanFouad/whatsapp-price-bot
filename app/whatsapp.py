"""A thin WhatsApp Cloud API client.

With a token and phone number id configured it posts to the real Graph API.
Without them the demo runs in dry-run mode: the exact payload it would send is
returned and logged, so the same code path is exercised end to end.
"""

import json
import urllib.error
import urllib.request

GRAPH_VERSION = "v21.0"


class CloudClient:
    def __init__(self, token="", phone_number_id="", base_url="https://graph.facebook.com"):
        self.token = token
        self.phone_number_id = phone_number_id
        self.base_url = base_url

    @property
    def live(self):
        return bool(self.token and self.phone_number_id)

    def _post(self, payload):
        url = f"{self.base_url}/{GRAPH_VERSION}/{self.phone_number_id}/messages"
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return {"ok": True, "status": response.status,
                        "body": json.loads(response.read().decode("utf-8") or "{}")}
        except urllib.error.HTTPError as error:
            return {"ok": False, "status": error.code, "body": error.read().decode("utf-8", "replace")}
        except urllib.error.URLError as error:
            return {"ok": False, "status": 0, "body": str(error)}

    def send_text(self, to, body):
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"preview_url": False, "body": body},
        }
        if not self.live:
            return {"ok": True, "dry_run": True, "payload": payload}
        return self._post(payload)

    def send_document(self, to, link, filename, caption=""):
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "document",
            "document": {"link": link, "filename": filename, "caption": caption},
        }
        if not self.live:
            return {"ok": True, "dry_run": True, "payload": payload}
        return self._post(payload)

    def mark_read(self, message_id):
        payload = {"messaging_product": "whatsapp", "status": "read", "message_id": message_id}
        if not self.live:
            return {"ok": True, "dry_run": True, "payload": payload}
        return self._post(payload)
