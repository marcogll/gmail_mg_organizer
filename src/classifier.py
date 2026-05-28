#!/usr/bin/env python3
"""
classifier.py — Deterministic rule engine for email classification.
No AI. No ML. Just JSON rules + string matching.
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple


class RuleEngine:
    def __init__(self, config_dir: Path = Path("config")):
        self.config_dir = config_dir
        self.rules = self._load_rules()
        self.lists = self._load_lists()

    def _load_rules(self) -> List[Dict[str, Any]]:
        rules_path = self.config_dir / "rules.json"
        with open(rules_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        rules = data.get("rules", [])
        # Sort by priority ascending (lower number = higher priority)
        rules.sort(key=lambda r: r.get("priority", 999))
        return rules

    def _load_lists(self) -> Dict[str, List[str]]:
        lists = {}
        for name in ["whitelist", "finance", "dev", "promo", "updates"]:
            path = self.config_dir / f"{name}.json"
            if path.exists():
                with open(path, "r", encoding="utf-8") as f:
                    lists[name] = json.load(f)
            else:
                lists[name] = []
        return lists

    def _normalize_sender(self, sender: str) -> str:
        """Extract email from 'Name <email@domain.com>' format."""
        match = re.search(r'<([^>]+)>', sender)
        if match:
            return match.group(1).lower().strip()
        return sender.lower().strip()

    def _match_sender_in_list(self, sender: str, list_name: str) -> bool:
        """Check if sender (or domain) matches any entry in the list."""
        sender_norm = self._normalize_sender(sender)
        for entry in self.lists.get(list_name, []):
            entry = entry.lower().strip()
            # Exact match
            if sender_norm == entry:
                return True
            # Domain suffix match (e.g., "stripe.com" matches "billing@stripe.com")
            if entry.startswith("@") or "." in entry:
                if sender_norm.endswith(entry) or ("@" in sender_norm and sender_norm.split("@")[1] == entry):
                    return True
            # Partial match (e.g., "notifications@github.com" contains "github")
            if entry.replace("@", "").replace(".", "") in sender_norm.replace("@", "").replace(".", ""):
                return True
        return False

    def _match_subject_contains(self, subject: str, keywords: List[str]) -> bool:
        """Case-insensitive keyword matching in subject."""
        subject_lower = subject.lower()
        return any(kw.lower() in subject_lower for kw in keywords)

    def _match_body_contains(self, body: str, keywords: List[str]) -> bool:
        """Case-insensitive keyword matching in body."""
        body_lower = body.lower()
        return any(kw.lower() in body_lower for kw in keywords)

    def classify(self, email: Dict[str, Any]) -> Tuple[str, List[str], Dict[str, Any]]:
        """
        Classify a single email.
        Returns: (label, actions, matched_rule)
        """
        sender = email.get("from", "")
        subject = email.get("subject", "")
        body = email.get("body", "")

        for rule in self.rules:
            match_type = rule.get("match", "")
            matched = False

            if match_type == "always":
                matched = True
            elif match_type == "sender_in_list":
                list_name = rule.get("list", "")
                matched = self._match_sender_in_list(sender, list_name)
            elif match_type == "subject_contains":
                keywords = rule.get("keywords", [])
                matched = self._match_subject_contains(subject, keywords)
            elif match_type == "body_contains":
                keywords = rule.get("keywords", [])
                matched = self._match_body_contains(body, keywords)
            elif match_type == "sender_contains":
                keywords = rule.get("keywords", [])
                matched = self._match_subject_contains(sender, keywords)

            if matched:
                label = rule.get("label", "📥 Unsorted")
                actions = rule.get("actions", [])
                return label, actions, rule

        return "📥 Unsorted", [], {"id": "fallback", "priority": 999}

    def classify_batch(self, emails: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Classify multiple emails, adding 'mg_label', 'mg_actions', 'mg_rule' keys."""
        results = []
        for email in emails:
            label, actions, rule = self.classify(email)
            email_copy = dict(email)
            email_copy["mg_label"] = label
            email_copy["mg_actions"] = actions
            email_copy["mg_rule"] = rule.get("id", "unknown")
            results.append(email_copy)
        return results


def load_config_and_classify(config_dir: str, emails: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convenience function for external callers."""
    engine = RuleEngine(Path(config_dir))
    return engine.classify_batch(emails)
