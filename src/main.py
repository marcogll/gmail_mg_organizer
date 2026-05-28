#!/usr/bin/env python3
"""
main.py — Orchestrator for gmail_mg_organizer.
Entry point: classify, clean, digest, or all.
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from gog_wrapper import GogWrapper, parse_thread_messages
from classifier import RuleEngine
from cleaner import Cleaner
from reply_detector import ReplyDetector
from digest import DigestGenerator
from notifier import Notifier


def setup_logging(log_dir: Path = Path("logs")):
    """Setup rotating daily logs."""
    log_dir.mkdir(exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log_file = log_dir / f"{today}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logging.getLogger("mg_organizer")


def fetch_emails(gog: GogWrapper, since_hours: int = 24) -> list:
    """Fetch recent unread + inbox emails from Gmail."""
    logger = logging.getLogger("mg_organizer")
    logger.info(f"Fetching emails from last {since_hours}h...")

    # Search for unread OR recent emails
    query = f"newer_than:{max(since_hours // 24, 1)}d"
    threads = gog.search(query, max_results=100)

    all_emails = []
    seen_threads = set()

    for thread_summary in threads:
        thread_id = thread_summary.get("id")
        if thread_id in seen_threads:
            continue
        seen_threads.add(thread_id)

        try:
            thread = gog.get_thread(thread_id)
            messages = parse_thread_messages(thread)
            # Only keep the most recent message per thread for classification
            if messages:
                latest = max(messages, key=lambda m: m.get("internal_date", ""))
                all_emails.append(latest)
        except Exception as e:
            logger.warning(f"Failed to fetch thread {thread_id}: {e}")

    logger.info(f"Fetched {len(all_emails)} emails from {len(seen_threads)} threads")
    return all_emails


def apply_labels(gog: GogWrapper, emails: list, dry_run: bool = True) -> dict:
    """Apply Gmail labels based on classification."""
    logger = logging.getLogger("mg_organizer")
    applied = 0
    errors = 0

    for email in emails:
        label = email.get("mg_label", "")
        thread_id = email.get("thread_id", "")
        if not label or not thread_id:
            continue

        # Convert emoji label to a Gmail-safe label name
        # Gmail labels can't have emojis easily, so we map them
        label_map = {
            "💼 Action-Required": "MG-Action-Required",
            "🗓️ Meeting": "MG-Meeting",
            "💰 Finance": "MG-Finance",
            "🔧 Dev/Sys": "MG-DevSys",
            "🔐 2FA": "MG-2FA",
            "📢 Marketing": "MG-Marketing",
            "📡 Updates": "MG-Updates",
            "📥 Unsorted": "MG-Unsorted",
            "⚠️ Needs-Reply": "MG-Needs-Reply",
        }
        gmail_label = label_map.get(label, label)

        log_msg = f"[LABEL] {gmail_label} -> thread:{thread_id} | {email.get('subject', '')[:50]}"

        if dry_run:
            logger.info(f"[DRY-RUN] {log_msg}")
            applied += 1
        else:
            try:
                gog.modify_labels(thread_id, add_labels=[gmail_label])
                logger.info(f"[DONE] {log_msg}")
                applied += 1
            except Exception as e:
                logger.error(f"[ERROR] {log_msg} | {e}")
                errors += 1

    return {"applied": applied, "errors": errors}


def main():
    parser = argparse.ArgumentParser(
        description="Gmail MG Organizer — Rule-based inbox management",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python src/main.py classify --since 24          # Classify last 24h
  python src/main.py clean --since 48 --dry-run     # Preview cleanup
  python src/main.py digest                         # Generate digest only
  python src/main.py all --since 24                 # Full pipeline
  python src/main.py all --no-dry-run               # Execute for real
""",
    )
    parser.add_argument(
        "command",
        choices=["classify", "clean", "digest", "all"],
        help="Operation to perform",
    )
    parser.add_argument(
        "--since", type=int, default=24,
        help="Hours back to look (default: 24)",
    )
    parser.add_argument(
        "--config", type=str, default="config",
        help="Config directory (default: config/)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", default=True,
        help="Preview actions without executing (default: True)",
    )
    parser.add_argument(
        "--no-dry-run", action="store_false", dest="dry_run",
        help="Actually execute label changes and archives",
    )
    parser.add_argument(
        "--account", type=str, default=None,
        help="Gog account override (default: from env GOG_ACCOUNT)",
    )
    parser.add_argument(
        "--notify", action="store_true",
        help="Send digest to Telegram after completion",
    )
    parser.add_argument(
        "--version", action="version", version="%(prog)s 1.0.0",
    )

    args = parser.parse_args()

    # Setup
    logger = setup_logging()
    config_dir = Path(args.config)
    account = args.account or os.getenv("GOG_ACCOUNT")

    logger.info(f"=== Gmail MG Organizer v1.0 | command={args.command} | dry_run={args.dry_run} ===")

    # Init gog
    gog = GogWrapper(account=account)

    # Init components
    classifier = RuleEngine(config_dir)
    cleaner = Cleaner(gog, dry_run=args.dry_run)
    reply_detector = ReplyDetector(gog)
    digest_gen = DigestGenerator(account_name="Marco")
    notifier = Notifier()

    # Fetch emails
    emails = fetch_emails(gog, since_hours=args.since)
    if not emails:
        logger.info("No emails found. Exiting.")
        if args.notify:
            notifier.send("📬 Gmail Digest — Sin nuevos correos en las últimas {}h.".format(args.since))
        return

    # Track results
    results = {
        "classified": [],
        "cleaned_stats": {},
        "needs_reply": [],
        "auto_archived": [],
        "labels_applied": {},
    }

    # === CLASSIFY ===
    if args.command in ("classify", "all"):
        logger.info("Running classifier...")
        classified = classifier.classify_batch(emails)
        results["classified"] = classified

        # Count by label
        label_counts = {}
        for e in classified:
            lbl = e.get("mg_label", "")
            label_counts[lbl] = label_counts.get(lbl, 0) + 1
        logger.info(f"Classification results: {json.dumps(label_counts, ensure_ascii=False)}")

        # Apply labels to Gmail
        label_results = apply_labels(gog, classified, dry_run=args.dry_run)
        results["labels_applied"] = label_results

    # === CLEAN ===
    if args.command in ("clean", "all"):
        logger.info("Running cleaner...")
        # Only clean emails that have been classified
        to_clean = results["classified"] if results["classified"] else emails
        clean_stats = cleaner.process(to_clean)
        results["cleaned_stats"] = clean_stats
        logger.info(f"Cleanup results: {json.dumps(clean_stats)}")

        # Track which were auto-archived
        for e in to_clean:
            if cleaner.should_archive(e):
                results["auto_archived"].append(e)

    # === REPLY DETECTOR ===
    if args.command in ("classify", "all", "digest"):
        logger.info("Running reply detector...")
        needs_reply = reply_detector.detect_from_email_list(
            results["classified"] if results["classified"] else emails
        )
        results["needs_reply"] = needs_reply
        logger.info(f"Needs-reply flagged: {len(needs_reply)}")

        # Apply Needs-Reply label
        if needs_reply:
            apply_labels(gog, needs_reply, dry_run=args.dry_run)

    # === DIGEST ===
    if args.command in ("digest", "all"):
        logger.info("Generating digest...")
        digest = digest_gen.generate(results)
        print("\n" + "=" * 50)
        print(digest)
        print("=" * 50 + "\n")

        if args.notify:
            notifier.send(digest)
            logger.info("Digest sent to notifier.")

    # === SUMMARY ===
    logger.info("=== Pipeline complete ===")
    logger.info(f"  Emails processed: {len(emails)}")
    logger.info(f"  Classified: {len(results['classified'])}")
    logger.info(f"  Auto-archived: {results['cleaned_stats'].get('archived', 0)}")
    logger.info(f"  Needs-reply: {len(results['needs_reply'])}")


if __name__ == "__main__":
    main()
