"""Check the local launcher twice against a disposable database."""

import sys, os, tempfile, secrets, subprocess, time
from pathlib import Path
import httpx
from datetime import datetime, timezone, timedelta

with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ)
    env.update(
        ADMIN_PASSWORD=secrets.token_urlsafe(),
        ALLOW_EXTERNAL_AI_PROCESSING="false",
        ENABLE_TEST_MESSAGING="false",
        JWT_SECRET=secrets.token_urlsafe(40),
        PYTHONPATH=str(
            Path(sys.prefix)
            / (
                "Lib/site-packages"
                if os.name == "nt"
                else "lib/python3.12/site-packages"
            )
        ),
        DATABASE_URL=os.getenv("DISPOSABLE_POSTGRES_URL")
        or "sqlite:///" + Path(tmp, "smoke.db").as_posix(),
    )
    for phase in [1, 2]:
        proc = subprocess.Popen([sys._base_executable, "run.py"], env=env)
        try:
            with httpx.Client(
                base_url="http://127.0.0.1:8080", timeout=15, trust_env=False
            ) as client:
                for i in range(160):
                    assert proc.poll() is None
                    try:
                        check = client.get("/api/health").raise_for_status().json()
                        break
                    except httpx.ConnectError:
                        time.sleep(0.25)
                else:
                    raise RuntimeError("Startup timeout")
                assert "AGAZHI" in client.get("/").text
                for port in (8101, 8102):
                    assert (
                        "AUTHORIZED TEST" in client.get(f"http://127.0.0.1:{port}").text
                    )
                token = (
                    client.post(
                        "/api/login",
                        json=dict(name="admin", password=env["ADMIN_PASSWORD"]),
                    )
                    .raise_for_status()
                    .json()["token"]
                )
                client.headers["Authorization"] = "Bearer " + token
                if phase == 1:
                    case = (
                        client.post(
                            "/api/cases",
                            json=dict(
                                reference="smoke",
                                title="Test",
                                objective="Product variations",
                                expiry=(
                                    datetime.now(timezone.utc) + timedelta(days=1)
                                ).isoformat(),
                                limit=2,
                                consent=True,
                            ),
                        )
                        .raise_for_status()
                        .json()
                    )
                assert (
                    client.get("/api/cases/" + case)
                    .raise_for_status()
                    .json()["case"]["reference"]
                    == "smoke"
                )
                print(check["database"], "startup", phase, "passed", flush=True)
        finally:
            proc.terminate()
            proc.wait()
