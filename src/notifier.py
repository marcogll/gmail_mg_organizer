#!/usr/bin/env python3
"""
notifier.py — Send digest to Telegram or other channels.
Uses OpenClaw's cron/webhook or simple Telegram bot API.
"""

import os
import requests
from typing import Optional


class Notifier:
    def __init__(self, telegram_token: Optional[str] = None,
                 chat_id: Optional[str] = None,
                 openclaw_webhook: Optional[str] = None):
        self.telegram_token = telegram_token or os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID")
        self.openclaw_webhook = openclaw_webhook or os.getenv("OPENCLAW_WEBHOOK_URL")

    def send_telegram(self, message: str) -> bool:
        """Send digest to Telegram via Bot API."""
        if not self.telegram_token or not self.chat_id:
            print("[Notifier] Telegram not configured. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.")
            return False

        url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }
        try:
            resp = requests.post(url, json=payload, timeout=15)
            resp.raise_for_status()
            return True
        except Exception as e:
            print(f"[Notifier] Telegram error: {e}")
            return False

    def send_openclaw(self, message: str) -> bool:
        """Send digest to OpenClaw webhook (if configured)."""
        if not self.openclaw_webhook:
            return False
        try:
            resp = requests.post(
                self.openclaw_webhook,
                json={"text": message},
                timeout=15,
                headers={"Content-Type": "application/json"}
            )
            resp.raise_for_status()
            return True
        except Exception as e:
            print(f"[Notifier] OpenClaw webhook error: {e}")
            return False

    def send(self, message: str) -> bool:
        """Try all configured channels."""
        ok = False
        if self.telegram_token:
            ok = self.send_telegram(message) or ok
        if self.openclaw_webhook:
            ok = self.send_openclaw(message) or ok
        return ok
