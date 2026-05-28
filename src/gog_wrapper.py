#!/usr/bin/env python3
"""
gog_wrapper.py — Thin wrapper over the gog CLI for Gmail operations.
No external API calls. Everything goes through subprocess.
"""

import json
import subprocess
import shlex
from pathlib import Path
from typing import List, Dict, Any, Optional


class GogError(Exception):
    pass


class GogWrapper:
    def __init__(self, account: Optional[str] = None):
        self.account = account
        self._check_gog()

    def _check_gog(self) -> None:
        try:
            subprocess.run(["gog", "version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise GogError("gog CLI not found. Install with: brew install steipete/tap/gogcli")

    def _run(self, cmd: List[str]) -> Dict[str, Any]:
        """Run a gog command and return parsed JSON."""
        if self.account:
            cmd = ["gog", "--account", self.account] + cmd[1:]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise GogError(f"gog failed: {result.stderr}")
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError:
            return {"raw": result.stdout}

    def search(self, query: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """Search emails by query. Returns list of thread summaries."""
        cmd = ["gog", "gmail", "search", query, "--max", str(max_results), "--json"]
        data = self._run(cmd)
        return data.get("threads", [])

    def get_thread(self, thread_id: str) -> Dict[str, Any]:
        """Get full thread with all messages."""
        cmd = ["gog", "gmail", "thread", thread_id, "--json"]
        data = self._run(cmd)
        return data.get("thread", {})

    def get_message(self, msg_id: str) -> Dict[str, Any]:
        """Get a single message by ID."""
        cmd = ["gog", "gmail", "message", msg_id, "--json"]
        data = self._run(cmd)
        return data

    def modify_labels(self, thread_id: str, add_labels: List[str] = None,
                      remove_labels: List[str] = None) -> bool:
        """Add/remove labels from a thread."""
        cmd = ["gog", "gmail", "modify", thread_id]
        if add_labels:
            for label in add_labels:
                cmd.extend(["--add-label", label])
        if remove_labels:
            for label in remove_labels:
                cmd.extend(["--remove-label", label])
        try:
            self._run(cmd)
            return True
        except GogError:
            return False

    def archive(self, thread_id: str) -> bool:
        """Archive a thread (remove INBOX label)."""
        return self.modify_labels(thread_id, remove_labels=["INBOX"])

    def mark_read(self, thread_id: str) -> bool:
        """Mark thread as read (remove UNREAD label)."""
        return self.modify_labels(thread_id, remove_labels=["UNREAD"])

    def list_labels(self) -> List[Dict[str, Any]]:
        """List all labels in the Gmail account."""
        cmd = ["gog", "gmail", "labels", "--json"]
        data = self._run(cmd)
        return data.get("labels", [])


def extract_headers(msg: Dict[str, Any]) -> Dict[str, str]:
    """Extract common headers from a message payload."""
    headers = {}
    for h in msg.get("payload", {}).get("headers", []):
        headers[h.get("name", "").lower()] = h.get("value", "")
    return headers


def extract_body_text(msg: Dict[str, Any]) -> str:
    """Extract plain text body from message parts."""
    import base64
    parts = msg.get("payload", {}).get("parts", [msg.get("payload", {})])
    for part in parts:
        if part.get("mimeType") == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                try:
                    return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                except Exception:
                    continue
    return ""


def parse_thread_messages(thread: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Parse all messages in a thread into structured dicts."""
    messages = []
    for msg in thread.get("messages", []):
        headers = extract_headers(msg)
        body = extract_body_text(msg)
        messages.append({
            "id": msg.get("id"),
            "thread_id": msg.get("threadId"),
            "history_id": msg.get("historyId"),
            "internal_date": msg.get("internalDate"),
            "labels": msg.get("labelIds", []),
            "from": headers.get("from", ""),
            "to": headers.get("to", ""),
            "subject": headers.get("subject", ""),
            "date": headers.get("date", ""),
            "body": body[:2000],  # truncate for memory
        })
    return messages
