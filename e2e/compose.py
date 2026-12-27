"""Check a fresh, isolated Compose project after startup."""

import os, json, httpx, secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

with httpx.Client(
    base_url="http://127.0.0.1:8080/api/", timeout=60, trust_env=False
) as api:
    check = api.get("health").raise_for_status().json()
    assert check["database"] == "postgresql"

    def post(path, **data):
        return api.post(path, json=data).raise_for_status().json()

    token = post("login", name="admin", password=os.environ["ADMIN_PASSWORD"])["token"]
    api.headers["Authorization"] = "Bearer " + token
    case = "cases/" + post(
        "cases",
        reference=secrets.token_hex(5),
        title="Container verification",
        objective="Product availability",
        consent=True,
        limit=4,
        expiry=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
    )
    for name in ("Shop A", "Shop B"):
        t = "threads/" + post(
            case + "/threads", platform=name, account="fixture", consent=True
        )
        post(t + "/control/submit")
        post(t + "/control/approve")
        post(t + "/shop")
    snapshot = api.get(case).raise_for_status().json()
    assert len(snapshot["messages"]) == 4
    result = dict(
        database=check["database"],
        messages=len(snapshot["messages"]),
        shops=[t["platform"] for t in snapshot["threads"]],
    )
    print(result)
    Path("verification/compose-smoke.json").write_text(json.dumps(result, indent=2))
