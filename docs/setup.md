# Setup Guide — Gmail MG Organizer

## Prerequisites

1. Python 3.11+
2. `gog` CLI installed and authenticated
3. `jq` (optional, for debugging)

## Step 1: Verify gog Authentication

```bash
gog auth list
# Should show: marcogll.im@gmail.com
```

If not authenticated:
```bash
gog auth credentials /path/to/client_secret.json
gog auth add marcogll.im@gmail.com --services gmail
gog auth list
```

## Step 2: Create Gmail Labels

The script uses these labels. Create them in Gmail once:

```bash
# Use gog to create labels (if supported by your gog version)
# Or create manually in Gmail web UI:
#
# 1. Go to https://mail.google.com
# 2. Right sidebar → scroll to bottom → "Create new label"
# 3. Create:
#    - MG-Action-Required
#    - MG-Meeting
#    - MG-Finance
#    - MG-DevSys
#    - MG-2FA
#    - MG-Marketing
#    - MG-Updates
#    - MG-Unsorted
#    - MG-Needs-Reply
```

Or use this script:

```bash
#!/bin/bash
LABELS=("MG-Action-Required" "MG-Meeting" "MG-Finance" "MG-DevSys" "MG-2FA" "MG-Marketing" "MG-Updates" "MG-Unsorted" "MG-Needs-Reply")
for label in "${LABELS[@]}"; do
  echo "Creating label: $label"
  gog gmail label-create "$label" || echo "Label $label may already exist"
done
```

## Step 3: Configure Sender Lists

Edit the JSON files in `config/` to match Marco's contacts:

- `whitelist.json` — Critical business contacts (Gaby, Vanity, Anchor:23 partners)
- `finance.json` — Banks, Stripe, PayPal, EBANX, Canva billing
- `dev.json` — GitHub, Fizzy, Soul 23 dev alerts
- `promo.json` — Sam's Club, Pinterest, course platforms
- `updates.json` — Google, Microsoft, Claude (non-critical)

## Step 4: Install Python Dependencies

```bash
cd gmail_mg_organizer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Step 5: Test Run (Dry-Run)

```bash
# Preview what would happen (no changes to Gmail)
python src/main.py all --since 24 --dry-run
```

You should see output like:
```
[DRY-RUN] [LABEL] MG-Action-Required -> thread:19e6c... | Re: Información de pago...
[DRY-RUN] [ARCHIVE] 📡 Updates | Gracias por tus contribuciones... | thread:19e5...
```

## Step 6: Execute for Real

```bash
# First run: just classify (safer)
python src/main.py classify --since 24 --no-dry-run

# Then full pipeline
python src/main.py all --since 24 --no-dry-run
```

## Step 7: Cron Setup

```bash
crontab -e
```

Add:
```cron
# Gmail organizer: classify + clean every 3 hours
0 */3 * * * cd /home/marco/.openclaw/workspace/gmail_mg_organizer && /home/marco/.openclaw/workspace/gmail_mg_organizer/.venv/bin/python src/main.py all --since 3 --no-dry-run >> logs/cron.log 2>&1

# Daily digest at 8 AM Monterrey time (13:00 UTC)
0 13 * * * cd /home/marco/.openclaw/workspace/gmail_mg_organizer && /home/marco/.openclaw/workspace/gmail_mg_organizer/.venv/bin/python src/main.py digest --since 24 --notify >> logs/cron.log 2>&1
```

## Step 8: Telegram Notifications (Optional)

1. Create a Telegram bot via [@BotFather](https://t.me/botfather)
2. Get your chat ID via [@userinfobot](https://t.me/userinfobot)
3. Copy `.env.example` to `.env` and fill in:

```bash
cp .env.example .env
# Edit .env:
# TELEGRAM_BOT_TOKEN=your_token_here
# TELEGRAM_CHAT_ID=your_chat_id_here
```

4. Test:
```bash
python src/main.py digest --since 24 --notify --no-dry-run
```

## Troubleshooting

### "gog CLI not found"
```bash
brew install steipete/tap/gogcli
# or download from https://gogcli.sh
```

### "Label does not exist"
Create the label manually in Gmail first. The script can't auto-create labels via gog.

### "Too many requests"
gog uses Gmail API quotas. If you hit limits, reduce `--since` hours or add `sleep` between calls.

### "Unicode error in logs"
Make sure your terminal supports UTF-8:
```bash
export LANG=en_US.UTF-8
```

## Security Notes

- `gog` stores OAuth tokens in `~/.config/gog/`. Protect this directory.
- `.env` file contains secrets. Never commit it:
  ```bash
  echo ".env" >> .gitignore
  ```
- The script never reads email bodies beyond the first 2000 chars (for keyword matching).
- No data leaves your machine except Telegram notifications (which only include sender + subject).

---

*Setup guide v1.0 — 2026-05-28*
