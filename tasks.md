# tasks.md — Gmail MG Organizer Implementation

## Roadmap

### M1: Rule Engine Core (classifier.py)
- [ ] Create `config/rules.json` with all classification rules
- [ ] Create `config/whitelist.json`, `finance.json`, `dev.json`, `promo.json`, `updates.json`
- [ ] Implement `src/gog_wrapper.py` — thin wrapper for `gog gmail search/modify`
- [ ] Implement `src/classifier.py` — load rules, evaluate emails, return label + actions
- [ ] Add rule priority system (first match wins)
- [ ] Add keyword matching (subject_contains, sender_contains, body_contains)
- [ ] Add sender list matching (sender_in_list)
- [ ] Test classifier with sample emails from Marco's inbox

### M2: Auto-Cleanup (cleaner.py)
- [ ] Implement `src/cleaner.py` — evaluate auto-archive rules by label + age
- [ ] Rule: 2FA codes → archive after 6h (read) or 24h (any state)
- [ ] Rule: Marketing → archive after 3 days
- [ ] Rule: Updates → archive after 1 day
- [ ] Rule: Finance confirmations → archive after 7 days
- [ ] Add `--dry-run` flag to preview actions without executing
- [ ] Log all actions to `logs/YYYY-MM-DD.log`

### M3: Daily Digest (digest.py + notifier.py)
- [ ] Implement `src/digest.py` — aggregate stats from last 24h
- [ ] Generate Markdown digest with sections: Action-Required, Meeting, Needs-Reply, Auto-archived
- [ ] Implement `src/notifier.py` — send digest to Telegram via OpenClaw
- [ ] Add `--digest` flag to `main.py`
- [ ] Format digest for mobile readability ( Telegram )

### M4: Reply Detector (reply_detector.py)
- [ ] Implement `src/reply_detector.py` — scan threads for "awaiting reply" keywords
- [ ] Keywords: "quedo pendiente", "quedo atento", "confirma", "hazme saber", "¿te funciona?", "me avisas"
- [ ] Check if Marco has replied in the same thread within 48h
- [ ] Label unmatched threads as `⚠️ Needs-Reply`
- [ ] Include Needs-Reply count in digest header

### M5: Orchestrator & Scheduling
- [ ] Implement `src/main.py` with subcommands: `classify`, `clean`, `digest`, `all`
- [ ] Add `--dry-run` global flag
- [ ] Add `--since` flag (default: 24h)
- [ ] Add `--config` flag (default: ./config/)
- [ ] Create cron example for running every 3 hours + daily digest at 8 AM
- [ ] Create systemd service example (optional)
- [ ] Add `logs/` directory with rotation (keep 30 days)

### M6: Polish & Packaging
- [ ] Write `README.md` with installation, setup, usage
- [ ] Write `docs/setup.md` — gog auth, label creation in Gmail, cron setup
- [ ] Add `requirements.txt`
- [ ] Add `.env.example`
- [ ] Create simple test suite with mocked gog responses
- [ ] Add `--version` flag
- [ ] Tag v1.0 release

### Future Ideas (Post-MVP)
- [ ] Web dashboard (simple HTML) showing inbox stats
- [ ] Slack integration (alternative to Telegram)
- [ ] Custom rules editor (TOML/JSON via CLI)
- [ ] Bayesian spam filter (local, trained on Marco's data)
- [ ] Integration with Google Calendar — auto-detect meeting emails and add to calendar

---

## Daily Log

### 2026-05-28
- Repo created: `gmail_mg_organizer/`
- PRD written: rule-based classification, no AI dependency
- Tasks roadmap defined: M1-M6, 4-day estimate
- Next: M1 — begin `classifier.py` and config files

---

*tasks.md v1.0 — 2026-05-28*
