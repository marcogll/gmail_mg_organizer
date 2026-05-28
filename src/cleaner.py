#!/usr/bin/env python3
"""
cleaner.py — Auto-archive and cleanup based on label + age rules.
Deterministic. No AI.
"""

import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

from gog_wrapper import GogWrapper


class Cleaner:
    def __init__(self, gog: GogWrapper, dry_run: bool = True):
        self.gog = gog
        self.dry_run = dry_run
        self.actions_log: List[str] = []

    def _parse_gmail_date(self, date_str: str) -> Optional[datetime]:
        """Parse Gmail date string to datetime."""
        # Common formats: "Fri, 22 May 2026 14:32:18 -0400"
        formats = [
            "%a, %d %b %Y %H:%M:%S %z",
            "%d %b %Y %H:%M:%S %z",
            "%Y-%m-%d %H:%M:%S %z",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        return None

    def _hours_since(self, date_str: str) -> float:
        """Return hours since the email date."""
        dt = self._parse_gmail_date(date_str)
        if not dt:
            return 0.0
        now = datetime.now(timezone.utc)
        # Ensure dt is timezone-aware
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        diff = now - dt
        return diff.total_seconds() / 3600

    def should_archive(self, email: Dict[str, Any]) -> bool:
        """
        Determine if an email should be auto-archived based on label + age.
        Returns True if should archive.
        """
        label = email.get("mg_label", "")
        actions = email.get("mg_actions", [])
        date_str = email.get("date", "")
        labels = email.get("labels", [])
        is_unread = "UNREAD" in labels
        hours = self._hours_since(date_str)

        # Check explicit auto-archive actions from rules
        for action in actions:
            if action.startswith("auto_archive_after_hours:"):
                try:
                    threshold = int(action.split(":")[1])
                    if hours >= threshold:
                        return True
                except (ValueError, IndexError):
                    pass
            elif action == "auto_archive_now":
                return True

        # Hard-coded cleanup rules
        if label == "🔐 2FA":
            if is_unread and hours >= 6:
                return True
            if hours >= 24:
                return True

        if label == "📢 Marketing" and hours >= 72:
            return True

        if label == "📡 Updates" and hours >= 24:
            return True

        if label == "💰 Finance":
            # Payment confirmations older than 7 days
            subject = email.get("subject", "").lower()
            if ("confirmado" in subject or "receipt" in subject or
                "invoice" in subject or "payment confirmed" in subject):
                if hours >= 168:  # 7 days
                    return True

        return False

    def process(self, emails: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Process a batch of emails. Returns stats.
        """
        stats = {"archived": 0, "marked_read": 0, "skipped": 0, "errors": 0}

        for email in emails:
            thread_id = email.get("thread_id", "")
            if not thread_id:
                stats["skipped"] += 1
                continue

            if self.should_archive(email):
                label = email.get("mg_label", "")
                subject = email.get("subject", "")[:50]
                log_msg = f"[ARCHIVE] {label} | {subject} | thread:{thread_id}"

                if self.dry_run:
                    self.actions_log.append(f"[DRY-RUN] {log_msg}")
                    stats["archived"] += 1
                else:
                    try:
                        self.gog.archive(thread_id)
                        self.gog.mark_read(thread_id)
                        self.actions_log.append(f"[DONE] {log_msg}")
                        stats["archived"] += 1
                        stats["marked_read"] += 1
                    except Exception as e:
                        self.actions_log.append(f"[ERROR] {log_msg} | {e}")
                        stats["errors"] += 1
            else:
                stats["skipped"] += 1

        return stats

    def get_logs(self) -> List[str]:
        return self.actions_log
