"""AGAZHI AI FastAPI application entrypoint.

Run locally with:
    uvicorn app.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.api import approvals, cases, connectors, conversations, indicators, reports
from app.config import settings
from app.database import init_db

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("agazhi")

UI_PATH = Path(__file__).resolve().parent / "ui" / "dashboard.html"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_dirs()
    init_db()
    logger.info("AGAZHI AI initialized (LLM=%s, evidence_dir=%s)", "enabled" if settings.llm_enabled else "fallback", settings.evidence_dir)
    yield


app = FastAPI(
    title="AGAZHI AI",
    description=(
        "Agentic AI-Powered Interactive Honeypot and Evidence-Linked Investigation Platform "
        "for Cybercrime Suspect Identification and Profiling (authorized test environments only)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(cases.router)
app.include_router(conversations.router)
app.include_router(indicators.router)
app.include_router(approvals.router)
app.include_router(reports.router)
app.include_router(connectors.router)


@app.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "app": "AGAZHI AI",
        "llm_mode": "openai_compatible" if settings.llm_enabled else "deterministic_fallback",
        "approved_ecommerce_sites": len(settings.ecommerce_approved_urls),
    }


@app.get("/", response_class=HTMLResponse)
def serve_dashboard() -> HTMLResponse:
    if UI_PATH.exists():
        return HTMLResponse(content=UI_PATH.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h1>AGAZHI AI</h1><p>Dashboard UI file missing.</p>", status_code=500)


# ---------------------------------------------------------------------------
# Two AUTHORIZED local mock e-commerce test websites for Playwright demos
# ---------------------------------------------------------------------------
@app.get("/test-sites/shop-alpha", response_class=HTMLResponse)
def test_shop_alpha() -> HTMLResponse:
    return HTMLResponse(
        content="""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"><title>Authorized Test Shop Alpha</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 20px; background: #f8fafc; color: #0f172a; }
    .banner { background: #dbeafe; border: 1px solid #93c5fd; padding: 10px 14px; border-radius: 8px; margin-bottom: 18px; font-size: 13px; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,.05); }
    .messages { border: 1px solid #e2e8f0; border-radius: 8px; min-height: 120px; padding: 12px; margin: 14px 0; background: #f8fafc; }
    .msg { padding: 8px 10px; border-radius: 6px; margin-bottom: 8px; font-size: 14px; }
    .seller { background: #e0f2fe; }
    .buyer { background: #dcfce7; text-align: right; }
    textarea { width: 100%; padding: 10px; border-radius: 6px; border: 1px solid #cbd5e1; box-sizing: border-box; }
    button { margin-top: 8px; background: #1d4ed8; color: #fff; border: none; padding: 10px 18px; border-radius: 6px; cursor: pointer; }
  </style>
</head>
<body>
  <div class="banner"><strong>AUTHORIZED TEST WEBSITE #1</strong> — Local synthetic storefront for AGAZHI AI Playwright verification.</div>
  <div class="card">
    <h2>Shop Alpha — Clearance Electronics (Test Demo)</h2>
    <p>Listing: <strong>Refurbished Phone Bundle — Rs. 4,999</strong> (synthetic test listing)</p>
    <div id="chat-log" class="messages" role="log">
      <div class="msg seller bot-reply" data-chat-reply>Support Desk (Demo): Ask about delivery or booking reference.</div>
    </div>
    <form id="chat-form">
      <textarea data-chat-input placeholder="Type your message to seller support..." rows="3"></textarea>
      <button type="submit" data-chat-send>Send</button>
    </form>
  </div>
  <script>
    document.getElementById('chat-form').addEventListener('submit', function(e) {
      e.preventDefault();
      const input = document.querySelector('[data-chat-input]');
      const log = document.getElementById('chat-log');
      const txt = input.value.trim();
      if (!txt) return;
      const b = document.createElement('div');
      b.className = 'msg buyer';
      b.textContent = 'You: ' + txt;
      log.appendChild(b);
      input.value = '';
      setTimeout(() => {
        const r = document.createElement('div');
        r.className = 'msg seller bot-reply';
        r.setAttribute('data-chat-reply', '');
        r.textContent = 'Seller (Synthetic Test): Booking ref ALPHA-9921. Contact desk@shopalpha-test.example or UPI alpha.demo@ybl for test invoice. Call +91 9876543210.';
        log.appendChild(r);
      }, 200);
    });
  </script>
</body>
</html>"""
    )


@app.get("/test-sites/shop-beta", response_class=HTMLResponse)
def test_shop_beta() -> HTMLResponse:
    return HTMLResponse(
        content="""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"><title>Authorized Test Shop Beta</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 20px; background: #f8fafc; color: #0f172a; }
    .banner { background: #fef3c7; border: 1px solid #fcd34d; padding: 10px 14px; border-radius: 8px; margin-bottom: 18px; font-size: 13px; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,.05); }
    .messages { border: 1px solid #e2e8f0; border-radius: 8px; min-height: 120px; padding: 12px; margin: 14px 0; background: #f8fafc; }
    .msg { padding: 8px 10px; border-radius: 6px; margin-bottom: 8px; font-size: 14px; }
    .seller { background: #ffedd5; }
    .buyer { background: #dcfce7; text-align: right; }
    textarea { width: 100%; padding: 10px; border-radius: 6px; border: 1px solid #cbd5e1; box-sizing: border-box; }
    button { margin-top: 8px; background: #b45309; color: #fff; border: none; padding: 10px 18px; border-radius: 6px; cursor: pointer; }
  </style>
</head>
<body>
  <div class="banner"><strong>AUTHORIZED TEST WEBSITE #2</strong> — Local synthetic courier/marketplace demo for AGAZHI AI Playwright verification.</div>
  <div class="card">
    <h2>Shop Beta — Express Parcel Portal (Test Demo)</h2>
    <p>Inquiry form for held parcel verification (synthetic demo environment).</p>
    <div id="chat-log" class="messages" role="log">
      <div class="msg seller support-reply" data-chat-reply>Dispatch Bot (Demo): Enter your inquiry to check demo dispatch details.</div>
    </div>
    <form id="inquiry-form">
      <textarea name="message" placeholder="Ask about your order or dispatch fee..." rows="3"></textarea>
      <button type="submit">Submit</button>
    </form>
  </div>
  <script>
    document.getElementById('inquiry-form').addEventListener('submit', function(e) {
      e.preventDefault();
      const input = document.querySelector('textarea[name="message"]');
      const log = document.getElementById('chat-log');
      const txt = input.value.trim();
      if (!txt) return;
      const b = document.createElement('div');
      b.className = 'msg buyer';
      b.textContent = 'Visitor: ' + txt;
      log.appendChild(b);
      input.value = '';
      setTimeout(() => {
        const r = document.createElement('div');
        r.className = 'msg seller support-reply';
        r.setAttribute('data-chat-reply', '');
        r.textContent = 'Agent (Synthetic Test): Parcel held in Mumbai hub. Alternate contact +91 9876543210, portal https://shopbeta-test.example/track?id=77, UPI beta.desk@okicici.';
        log.appendChild(r);
      }, 200);
    });
  </script>
</body>
</html>"""
    )
