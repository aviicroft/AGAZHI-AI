"""Run against a disposable local database. Requires a built frontend."""

import os, time, sys, subprocess, tempfile, secrets, urllib.request, json, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
import reports
from pypdf import PdfReader
from openpyxl import load_workbook

procs = []


def launch(*args):
    procs.append(
        subprocess.Popen(
            [sys._base_executable, *args],
            cwd=root,
            env={
                **os.environ,
                "PYTHONPATH": str(Path(reports.__file__).parent)
                + os.pathsep
                + str(
                    Path(sys.prefix)
                    / (
                        "Lib/site-packages"
                        if os.name == "nt"
                        else "lib/python3.12/site-packages"
                    )
                ),
            },
        )
    )


def wait(url):
    for _ in range(80):
        if any(p.poll() is not None for p in procs):
            raise RuntimeError("Server stopped")
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                if r.status == 200:
                    return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError(url)


with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(
        ADMIN_PASSWORD=secrets.token_urlsafe(),
        DATABASE_URL="sqlite:///" + Path(tmp, "demo.db").as_posix(),
        JWT_SECRET=secrets.token_urlsafe(48),
        ALLOW_EXTERNAL_AI_PROCESSING="false",
        ENABLE_TEST_MESSAGING="false",
        SHOP_NETWORK="local",
    )
    try:
        for args in [["-m", "alembic", "upgrade", "head"], ["main.py"]]:
            subprocess.run([sys.executable, *args], cwd=root / "backend", check=True)
        for shop, port in [("A", "8101"), ("B", "8102")]:
            launch("test-sites/shop.py", shop, port)
            wait("http://127.0.0.1:" + port)
        launch(
            "-c",
            "import sys;sys.path.insert(0,'backend');from main import app;from fastapi.staticfiles import StaticFiles;import uvicorn;app.mount('/',StaticFiles(directory='frontend/dist',html=True));uvicorn.run(app,port=8180,log_level='warning')",
        )
        wait("http://127.0.0.1:8180/api/health")
        with sync_playwright() as play:
            browser = play.chromium.launch(
                channel="msedge" if os.name == "nt" else None
            )
            p = browser.new_page(viewport={"width": 1440, "height": 1000})
            p.set_default_timeout(45000)
            p.on("pageerror", lambda exc: print("Page error", exc))
            p.on(
                "response",
                lambda r: print(r.status, r.url) if r.status >= 400 else None,
            )
            p.goto("http://127.0.0.1:8180")

            def button(name, scope=p):
                import re

                scope.get_by_role(
                    "button", name=re.compile("^" + name + "$", re.I)
                ).click()

            def field(name):
                return p.locator('[name="' + name + '"]')

            def nav(label):
                p.get_by_role("link", name=label, exact=True).click()

            field("name").fill("admin")
            field("password").fill(os.environ["ADMIN_PASSWORD"])
            button("Sign in")
            button("New case")
            field("reference").fill("LAB-001")
            field("title").fill("Catalogue comparison")
            p.get_by_role("checkbox").check()
            button("Save case")
            for platform, account in [
                ("Lab A", "atlas"),
                ("Lab B", "birch"),
                ("Shop A", "harbour"),
                ("Shop B", "studio"),
            ]:
                field("platform").select_option(platform)
                field("account").fill(account)
                p.get_by_role("checkbox").check()
                button("Add participant")
                row = p.locator("article").filter(has_text=account)
                button("submit", row)
                button("approve", row)
                if platform.startswith("Lab"):
                    row.get_by_placeholder("Synthetic message").fill(
                        "Product: lamp; lab@example.invalid; payment: demo@upi"
                    )
                    button("Record message", row)
                    expect(row.get_by_text("Product:", exact=False)).to_be_visible()
                    button("pause", row)
                    expect(row.get_by_text("PAUSED")).to_be_visible()
                else:
                    for i, name in enumerate(["Run enquiry", "Try alternate layout"]):
                        button(name, row)
                        expect(row.locator("blockquote")).to_have_count(
                            2 * (i + 1), timeout=45000
                        )
                print(platform, "passed")
            nav("Correlation")
            row = p.locator("article").filter(has_text="lab@example.invalid").first
            row.get_by_placeholder("Review note or correction").fill(
                "Shared synthetic value only"
            )
            row.locator("select").select_option("ACCEPTED")
            button("Record review", row)
            expect(row.get_by_text("ACCEPTED", exact=True).first).to_be_visible()
            nav("Overview")
            p.wait_for_timeout(900)
            p.screenshot(path="verification/overview.png")
            nav("Reports")
            for fmt in ["pdf", "csv", "xlsx", "zip"]:
                with p.expect_download() as dl:
                    button(fmt)
                dest = root / "samples" / ("example." + fmt)
                dl.value.save_as(dest)
                if fmt == "pdf":
                    assert len(PdfReader(dest).pages) > 1 and all(
                        page.extract_text().count("Investigation report") == 1
                        for page in PdfReader(dest).pages
                    )
                if fmt == "csv":
                    assert "lab@example.invalid" in dest.read_text(encoding="utf8")
                if fmt == "xlsx":
                    assert load_workbook(dest).active.max_row > 10
                if fmt == "zip":
                    assert reports.verify(dest)
                    with zipfile.ZipFile(dest) as z:
                        assert len(json.loads(z.read("messages.json"))) == 10
                        assert any(
                            f["status"] == "ACCEPTED"
                            for f in json.loads(z.read("findings.json"))
                        )
                print(fmt, "passed")
            nav("Audit logs")
            expect(p.get_by_text("Export", exact=True).first).to_be_visible()
            browser.close()
            print("Local browser workflow passed")
    finally:
        for proc in procs:
            proc.terminate()
            proc.wait()
