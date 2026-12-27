"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _as_list(value: str | None) -> List[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass
class Settings:
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    app_host: str = field(default_factory=lambda: os.getenv("APP_HOST", "127.0.0.1"))
    app_port: int = field(default_factory=lambda: int(os.getenv("APP_PORT", "8000")))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'agazhi.db').as_posix()}")
    )
    evidence_dir: Path = field(
        default_factory=lambda: Path(os.getenv("EVIDENCE_DIR", str(BASE_DIR / "storage" / "evidence"))).resolve()
    )
    reports_dir: Path = field(
        default_factory=lambda: Path(os.getenv("REPORTS_DIR", str(BASE_DIR / "storage" / "reports"))).resolve()
    )
    allow_local_simulation: bool = field(
        default_factory=lambda: _as_bool(os.getenv("ALLOW_LOCAL_SIMULATION"), True)
    )
    investigator_api_key: str = field(default_factory=lambda: os.getenv("INVESTIGATOR_API_KEY", "").strip())

    # LLM settings (OpenAI-compatible endpoint)
    llm_api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", "").strip())
    llm_base_url: str = field(
        default_factory=lambda: os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    )
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o-mini").strip())
    llm_timeout_seconds: float = field(default_factory=lambda: float(os.getenv("LLM_TIMEOUT_SECONDS", "25")))

    # Telegram
    telegram_bot_token: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", "").strip())
    telegram_webhook_secret: str = field(default_factory=lambda: os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip())
    telegram_allowed_chat_ids: List[str] = field(
        default_factory=lambda: _as_list(os.getenv("TELEGRAM_ALLOWED_CHAT_IDS"))
    )

    # WhatsApp (Meta Graph API v19.0)
    whatsapp_access_token: str = field(default_factory=lambda: os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip())
    whatsapp_phone_number_id: str = field(default_factory=lambda: os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip())
    whatsapp_verify_token: str = field(
        default_factory=lambda: os.getenv("WHATSAPP_VERIFY_TOKEN", "agazhi_verify_token_change_me").strip()
    )
    whatsapp_app_secret: str = field(default_factory=lambda: os.getenv("WHATSAPP_APP_SECRET", "").strip())
    whatsapp_graph_version: str = field(default_factory=lambda: os.getenv("WHATSAPP_GRAPH_VERSION", "v19.0").strip())
    whatsapp_sandbox_mode: bool = field(default_factory=lambda: _as_bool(os.getenv("WHATSAPP_SANDBOX_MODE"), True))

    # Messenger
    messenger_page_access_token: str = field(
        default_factory=lambda: os.getenv("MESSENGER_PAGE_ACCESS_TOKEN", "").strip()
    )
    messenger_app_review_approved: bool = field(
        default_factory=lambda: _as_bool(os.getenv("MESSENGER_APP_REVIEW_APPROVED"), False)
    )

    # Instagram
    instagram_access_token: str = field(default_factory=lambda: os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip())
    instagram_app_review_approved: bool = field(
        default_factory=lambda: _as_bool(os.getenv("INSTAGRAM_APP_REVIEW_APPROVED"), False)
    )

    # X (Twitter)
    x_bearer_token: str = field(default_factory=lambda: os.getenv("X_BEARER_TOKEN", "").strip())
    x_access_token: str = field(default_factory=lambda: os.getenv("X_ACCESS_TOKEN", "").strip())
    x_dm_access_approved: bool = field(default_factory=lambda: _as_bool(os.getenv("X_DM_ACCESS_APPROVED"), False))

    # Authorized e-commerce test sites
    ecommerce_approved_urls: List[str] = field(
        default_factory=lambda: _as_list(
            os.getenv(
                "ECOMMERCE_APPROVED_URLS",
                "http://127.0.0.1:8000/test-sites/shop-alpha,http://127.0.0.1:8000/test-sites/shop-beta",
            )
        )
    )
    playwright_headless: bool = field(default_factory=lambda: _as_bool(os.getenv("PLAYWRIGHT_HEADLESS"), True))
    playwright_timeout_ms: int = field(default_factory=lambda: int(os.getenv("PLAYWRIGHT_TIMEOUT_MS", "15000")))

    def ensure_dirs(self) -> None:
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_api_key)


settings = Settings()
settings.ensure_dirs()
