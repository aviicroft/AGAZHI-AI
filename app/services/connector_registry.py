"""Singleton registry for all platform connectors."""

from __future__ import annotations

from app.connectors.base import BaseConnector
from app.connectors.ecommerce_connector import EcommerceConnector
from app.connectors.instagram_connector import InstagramConnector
from app.connectors.messenger_connector import MessengerConnector
from app.connectors.telegram_connector import TelegramConnector
from app.connectors.whatsapp_connector import WhatsAppConnector
from app.connectors.x_connector import XConnector

CONNECTORS: dict[str, BaseConnector] = {
    "telegram": TelegramConnector(),
    "whatsapp": WhatsAppConnector(),
    "messenger": MessengerConnector(),
    "instagram": InstagramConnector(),
    "x": XConnector(),
    "ecommerce": EcommerceConnector(),
}


def get_connector(platform: str) -> BaseConnector | None:
    return CONNECTORS.get(platform.lower().strip())


def list_connector_statuses() -> list[dict]:
    return [conn.get_status().to_dict() for conn in CONNECTORS.values()]
