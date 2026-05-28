#!/usr/bin/env python3
"""
digest.py — Generate a daily Markdown digest of inbox activity.
No AI. Pure aggregation and formatting.
"""

from datetime import datetime, timezone
from typing import Dict, List, Any


class DigestGenerator:
    def __init__(self, account_name: str = "Marco"):
        self.account_name = account_name

    def generate(self, stats: Dict[str, Any]) -> str:
        """
        Generate a Markdown digest from classification + cleanup stats.
        stats dict should contain:
        - new_emails: list of classified emails from last 24h
        - auto_archived: list of emails that were auto-archived
        - needs_reply: list of emails flagged as awaiting reply
        - cleaned_stats: dict from cleaner.process()
        """
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

        new_emails = stats.get("new_emails", [])
        auto_archived = stats.get("auto_archived", [])
        needs_reply = stats.get("needs_reply", [])
        cleaned = stats.get("cleaned_stats", {})

        # Group new emails by label
        by_label: Dict[str, List[Dict[str, Any]]] = {}
        for email in new_emails:
            label = email.get("mg_label", "📥 Unsorted")
            by_label.setdefault(label, []).append(email)

        lines = [
            f"📬 Gmail Digest — {self.account_name}",
            f"📅 {now}",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            f"📥 Nuevos (24h): {len(new_emails)}",
            f"🤖 Auto-archivados: {cleaned.get('archived', 0)}",
            f"⚠️ Pendientes de respuesta: {len(needs_reply)}",
            "",
        ]

        # Action-Required section
        action_required = by_label.get("💼 Action-Required", [])
        if action_required:
            lines.append("💼 Action-Required:")
            for email in action_required[:10]:
                sender = self._extract_name(email.get("from", "Unknown"))
                subject = email.get("subject", "")[:60]
                lines.append(f"  • [{sender}] {subject}")
            lines.append("")

        # Needs-Reply section
        if needs_reply:
            lines.append("⚠️ Needs-Reply (esperan tu respuesta):")
            for email in needs_reply[:10]:
                sender = self._extract_name(email.get("from", "Unknown"))
                subject = email.get("subject", "")[:60]
                keywords = email.get("needs_reply_keywords", [])
                hint = keywords[0] if keywords else ""
                lines.append(f"  • [{sender}] {subject}")
                if hint:
                    lines.append(f"    ↳ Detectado: \"{hint}\"")
            lines.append("")

        # Meeting section
        meetings = by_label.get("🗓️ Meeting", [])
        if meetings:
            lines.append("🗓️ Meeting / Agendar:")
            for email in meetings[:10]:
                sender = self._extract_name(email.get("from", "Unknown"))
                subject = email.get("subject", "")[:60]
                lines.append(f"  • [{sender}] {subject}")
            lines.append("")

        # Finance section
        finance = by_label.get("💰 Finance", [])
        if finance:
            lines.append("💰 Finance:")
            for email in finance[:10]:
                sender = self._extract_name(email.get("from", "Unknown"))
                subject = email.get("subject", "")[:60]
                lines.append(f"  • [{sender}] {subject}")
            lines.append("")

        # Dev/Sys section
        dev = by_label.get("🔧 Dev/Sys", [])
        if dev:
            unread_dev = [e for e in dev if "UNREAD" in e.get("labels", [])]
            if unread_dev:
                lines.append("🔧 Dev/Sys (sin revisar):")
                for email in unread_dev[:10]:
                    sender = self._extract_name(email.get("from", "Unknown"))
                    subject = email.get("subject", "")[:60]
                    lines.append(f"  • [{sender}] {subject}")
                lines.append("")

        # Auto-archived summary
        if auto_archived:
            lines.append("📡 Auto-archivados hoy:")
            archived_by_label: Dict[str, int] = {}
            for email in auto_archived:
                label = email.get("mg_label", "📥 Unsorted")
                archived_by_label[label] = archived_by_label.get(label, 0) + 1
            for label, count in archived_by_label.items():
                lines.append(f"  • {count}x {label}")
            lines.append("")

        # Footer
        lines.extend([
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "💡 Responde aquí para confirmar o dime si necesitas ayuda con alguno.",
        ])

        return "\n".join(lines)

    def _extract_name(self, sender: str) -> str:
        """Extract name from 'Name <email>' or just email."""
        import re
        match = re.search(r'^([^<]+)', sender)
        if match:
            return match.group(1).strip()[:20]
        return sender[:20]
