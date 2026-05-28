#!/usr/bin/env python3
"""
reply_detector.py — Detect emails where the other party is waiting for Marco's reply.
Uses keyword matching + thread analysis. No AI.
"""

import re
from typing import Dict, List, Any, Tuple
from gog_wrapper import GogWrapper


# Keywords that suggest someone is waiting for a response
AWAITING_KEYWORDS = [
    "quedo pendiente",
    "quedo atento",
    "quedo en espera",
    "confirma",
    "confírmame",
    "hazme saber",
    "hazme llegar",
    "¿te funciona?",
    "me avisas",
    "me confirmas",
    "me compartes",
    "me envías",
    "favor de confirmar",
    "favor de responder",
    "por favor responde",
    "por favor confirma",
    "necesito tu respuesta",
    "espero tu respuesta",
    "waiting for your reply",
    "please confirm",
    "please let me know",
    "looking forward to hearing",
    "get back to me",
]

# If Marco has replied with these, the thread is NOT awaiting reply
MARCO_REPLY_MARKERS = [
    "from:marco",
    "from:marcogll",
    "sent from my",
    "desde mi teléfono",
]


class ReplyDetector:
    def __init__(self, gog: GogWrapper):
        self.gog = gog

    def _is_awaiting_reply(self, email_body: str, email_subject: str) -> bool:
        """Check if the email content suggests awaiting a reply."""
        combined = (email_subject + " " + email_body).lower()
        return any(kw.lower() in combined for kw in AWAITING_KEYWORDS)

    def _marco_has_replied(self, thread_messages: List[Dict[str, Any]]) -> bool:
        """
        Check if Marco has sent a reply in this thread recently.
        We look at the last 2 messages. If the most recent is from Marco,
        or if there's a reply from Marco after the awaiting message.
        """
        # Sort by internal date (newest last)
        sorted_msgs = sorted(
            thread_messages,
            key=lambda m: m.get("internal_date", "")
        )

        if not sorted_msgs:
            return False

        # Check if the most recent message is from Marco
        last_msg = sorted_msgs[-1]
        sender = last_msg.get("from", "").lower()
        if "marco" in sender or "marcogll" in sender:
            return True

        # Check any recent message from Marco in the thread
        for msg in sorted_msgs:
            sender = msg.get("from", "").lower()
            if "marco" in sender or "marcogll" in sender:
                return True

        return False

    def detect(self, threads: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Analyze threads to find those awaiting Marco's reply.
        Input: list of thread dicts with 'messages' key.
        Returns: list of threads flagged as needs-reply.
        """
        needs_reply = []

        for thread in threads:
            messages = thread.get("messages", [])
            if not messages:
                continue

            # Get the most recent message
            sorted_msgs = sorted(
                messages,
                key=lambda m: m.get("internal_date", "")
            )
            last_msg = sorted_msgs[-1]

            # Skip if last message is from Marco (he already replied)
            sender = last_msg.get("from", "").lower()
            if "marco" in sender or "marcogll" in sender:
                continue

            # Check if the last message contains awaiting keywords
            body = last_msg.get("body", "")
            subject = last_msg.get("subject", "")

            if self._is_awaiting_reply(body, subject):
                # Double check Marco hasn't replied after this message
                if not self._marco_has_replied(sorted_msgs):
                    thread["needs_reply_reason"] = "Last message contains awaiting-reply keywords"
                    thread["needs_reply_keywords_found"] = [
                        kw for kw in AWAITING_KEYWORDS
                        if kw.lower() in (body + " " + subject).lower()
                    ]
                    needs_reply.append(thread)

        return needs_reply

    def detect_from_email_list(self, emails: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Simpler version: work on flat email list (not threads).
        Flags individual emails that are awaiting reply.
        """
        flagged = []
        for email in emails:
            sender = email.get("from", "").lower()
            if "marco" in sender or "marcogll" in sender:
                continue

            body = email.get("body", "")
            subject = email.get("subject", "")

            if self._is_awaiting_reply(body, subject):
                email["needs_reply"] = True
                email["needs_reply_keywords"] = [
                    kw for kw in AWAITING_KEYWORDS
                    if kw.lower() in (body + " " + subject).lower()
                ]
                flagged.append(email)

        return flagged
