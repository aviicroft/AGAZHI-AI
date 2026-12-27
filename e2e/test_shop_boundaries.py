"""Challenge pages on an allowlisted loopback fixture, never external hosts."""

import os, sys, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pytest
from playwright.sync_api import Error

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from shops import visit


def test_unknown_origin():
    with pytest.raises(KeyError):
        visit(
            "https://example.invalid", False, "Test", lambda _: pytest.fail("submitted")
        )


@pytest.mark.parametrize(
    "body",
    [
        "<h1>CAPTCHA required</h1>",
        '<input type="password">',
        '<a href="http://127.0.0.1:8102/details">View product</a>',
    ],
)
def test_stop(body, monkeypatch):
    monkeypatch.setenv("SHOP_NETWORK", "local")
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body.encode())

    with ThreadingHTTPServer(("127.0.0.1", 8101), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with pytest.raises((Error, ValueError)) as failure:
                visit("Shop A", False, "Test", lambda _: pytest.fail("submitted"))
            if "href" in body:
                assert "Unapproved product destination" in str(failure.value)
            else:
                assert "Challenge" in str(failure.value)
            assert seen == ["/"]
        finally:
            server.shutdown()
            thread.join()
