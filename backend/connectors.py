import os, hmac, re, httpx
from dataclasses import dataclass
from fastapi import HTTPException

get = os.getenv
channels = ["Telegram", "WhatsApp", "Messenger", "Instagram", "X"]


@dataclass
class Connector:
    platform: str

    def value(self, k):
        return get(self.platform.upper() + "_" + k, "")

    @property
    def peer(self):
        return self.value("PEER")

    @property
    def token(self):
        return self.value("TOKEN")

    @property
    def account(self):
        return self.value("ACCOUNT")

    def configured(self):
        if (
            get("ENABLE_TEST_MESSAGING") != "true"
            or not self.token
            or not self.peer.isdigit()
            or not self.account.isdigit()
        ):
            return False
        if self.platform == "Telegram":
            return len(self.value("SECRET")) >= 24
        if self.platform == "X":
            return True
        return bool(
            re.fullmatch(r"v\d+\.\d+", get("GRAPH_VERSION", ""))
            and self.value("SECRET")
            and self.value("VERIFY")
        )

    def status(self):
        return dict(
            platform=self.platform,
            status="PENDING_APPROVAL" if self.configured() else "RESTRICTED",
            verified=False,
            reason="Test configuration present, live proof pending"
            if self.configured()
            else "Disabled or incomplete configuration",
        )

    def verify(self, headers, body):
        if not self.configured() or self.platform == "X":
            raise HTTPException(403)
        secret = self.value("SECRET")
        if self.platform == "Telegram":
            expected, actual = (
                secret,
                headers.get("x-telegram-bot-api-secret-token", ""),
            )
        else:
            expected, actual = (
                "sha256=" + hmac.digest(secret.encode(), body, "sha256").hex(),
                headers.get("x-hub-signature-256", ""),
            )
        if not hmac.compare_digest(expected.encode(), actual.encode()):
            raise HTTPException(403)

    def receive(self, d):
        if self.platform == "Telegram":
            m = d["message"]
            if (
                m["chat"]["type"] == "private"
                and str(m["chat"]["id"]) == self.peer == str(m["from"]["id"])
                and not m["from"].get("is_bot")
            ):
                yield str(m["message_id"]), m["text"], m["date"]
        elif self.platform == "X":
            for m in d.get("data", []):
                if m.get("sender_id") == self.peer and m.get(
                    "dm_conversation_id"
                ) == "-".join(sorted([self.peer, self.account], key=int)):
                    yield m["id"], m["text"], m["created_at"]
        else:
            for entry in d["entry"]:
                if self.platform == "WhatsApp":
                    for change in entry["changes"]:
                        v = change["value"]
                        if v["metadata"]["phone_number_id"] == self.account:
                            for m in v.get("messages", []):
                                if m["from"] == self.peer and m["type"] == "text":
                                    yield (
                                        m["id"],
                                        m["text"]["body"],
                                        int(m["timestamp"]),
                                    )
                elif str(entry["id"]) == self.account:
                    for m in entry["messaging"]:
                        if (
                            m["sender"]["id"] == self.peer
                            and m["recipient"]["id"] == self.account
                            and not m["message"].get("is_echo")
                        ):
                            yield (
                                m["message"]["mid"],
                                m["message"]["text"],
                                int(m["timestamp"]) // 1000,
                            )

    def history(self):
        if self.platform != "X" or not self.configured():
            raise ValueError("History unsupported")
        r = httpx.get(
            "https://api.x.com/2/dm_conversations/with/" + self.peer + "/dm_events",
            params={"dm_event.fields": "sender_id,created_at,dm_conversation_id"},
            headers={"Authorization": "Bearer " + self.token},
            timeout=8,
        )
        r.raise_for_status()
        return list(self.receive(r.json()))

    def send(self, peer, text):
        if not self.configured() or peer != self.peer:
            raise ValueError("Recipient unavailable")
        headers = {"Authorization": "Bearer " + self.token}
        if self.platform == "Telegram":
            url = "https://api.telegram.org/bot" + self.token + "/sendMessage"
            headers = {}
            data = dict(chat_id=peer, text=text)
        elif self.platform == "X":
            url = "https://api.x.com/2/dm_conversations/with/" + peer + "/messages"
            data = dict(text=text)
        else:
            host = (
                "graph.instagram.com"
                if self.platform == "Instagram"
                else "graph.facebook.com"
            )
            url = f"https://{host}/{get('GRAPH_VERSION')}/{self.account}/messages"
            data = dict(recipient={"id": peer}, message={"text": text})
            if self.platform == "WhatsApp":
                data = dict(
                    messaging_product="whatsapp",
                    to=peer,
                    type="text",
                    text={"body": text},
                )
            if self.platform == "Messenger":
                data["messaging_type"] = "RESPONSE"
        r = httpx.post(url, headers=headers, json=data, timeout=8)
        r.raise_for_status()
        d = r.json()
        if self.platform == "Telegram":
            return str(d["result"]["message_id"])
        if self.platform == "WhatsApp":
            return d["messages"][0]["id"]
        if self.platform == "X":
            return d["data"]["dm_event_id"]
        return d["message_id"]
