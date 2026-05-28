# PRD — Gmail MG Organizer

## 1. Propósito

Script Python determinístico (sin IA) que organiza automáticamente la bandeja de Gmail de Marco (marcogll.im@gmail.com). Usa `gog` como backend y reglas predefinidas para clasificar, etiquetar, archivar y generar un digest diario.

**Filosofía:** Reglas sobre ML. Predecible, auditable, rápido.

---

## 2. Usuario Objetivo

- Marco Gallego — founder de Soul 23 y Vanity Experience
- Recibe ~50 correos/semana, 70% es ruido (updates, promos, 2FA)
- Necesita que lo urgente/importante no se pierda

---

## 3. Features Core

### 3.1 Clasificación por Reglas (`classifier.py`)

Evalúa cada email en este orden (primera coincidencia gana):

| Prioridad | Regla | Label Asignado | Acción |
|---|---|---|---|
| 1 | Remitente en `whitelist.json` (negocio crítico) | `💼 Action-Required` | None — solo label + notify |
| 2 | Asunto contiene palabras de reunión/agenda | `🗓️ Meeting` | None |
| 3 | Remitente en `finance.json` | `💰 Finance` | None |
| 4 | Asunto contiene "invoice", "payment", "receipt", "factura", "pago" | `💰 Finance` | None |
| 5 | Remitente en `dev.json` (sistemas, Fizzy) | `🔧 Dev/Sys` | Auto-archive si >24h y es código 2FA |
| 6 | Remitente en `promo.json` | `📢 Marketing` | Auto-archive si >3 días |
| 7 | Asunto contiene "unsubscribe", "promotional", "oferta", "descuento" | `📢 Marketing` | Auto-archive inmediato |
| 8 | Remitente en `updates.json` (Google, Microsoft no-crítico) | `📡 Updates` | Auto-archive inmediato |
| 9 | Asunto contiene "code:", "verification", "OTP", "security code" | `🔐 2FA` | Auto-archive si >6h |
| 10 | Default | `📥 Unsorted` | None |

### 3.2 Auto-Limpieza (`cleaner.py`)

Reglas de limpieza basadas en antigüedad + label:

| Label | Condición | Acción |
|---|---|---|
| `🔐 2FA` | > 6 horas y leído | Archivar + marcar leído |
| `🔐 2FA` | > 24 horas (cualquier estado) | Archivar + marcar leído |
| `📢 Marketing` | > 3 días | Archivar + marcar leído |
| `📡 Updates` | > 1 día | Archivar + marcar leído |
| `💰 Finance` | Confirmaciones de pago (>7 días) | Archivar + marcar leído |
| `🗓️ Meeting` | Evento ya pasado (sin reply abierto) | Archivar |

### 3.3 Digest Diario (`digest.py`)

Genera un resumen Markdown enviado a Telegram/OpenClaw:

```
📬 Gmail Digest — 2026-05-28
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📥 Nuevos hoy: 12
🤖 Auto-archivados: 8
📌 Pendientes de acción: 3

💼 Action-Required:
  • [10:42] Gaby — Re: Información de pago | Anchor:23
  • [14:30] Vanity | Partners — Partner Inbound

🗓️ Meeting (pendientes confirmar):
  • [09:15] Calendly — Nueva invitación

🔧 Dev/Sys (sin revisar):
  • [20:32] Fizzy — New notifications (2)

📡 Auto-archivados hoy:
  • 4x Google account updates
  • 2x Marketing promos
  • 2x 2FA codes (expirados)
```

### 3.4 Detección de "Needs-Reply" (`reply_detector.py`)

Heurística para detectar emails que esperan tu respuesta:

- El email dice "quedo pendiente", "quedo atento", "confirma", "hazme saber", "¿te funciona?"
- Y NO tienes un reply enviado en el mismo thread (últimas 48h)
- Label: `⚠️ Needs-Reply` + alta prioridad en digest

---

## 4. Arquitectura

```
gmail_mg_organizer/
├── src/
│   ├── main.py              # Entry point, orchestrator
│   ├── classifier.py        # Rule engine (no AI)
│   ├── cleaner.py           # Auto-archive logic
│   ├── digest.py            # Daily summary generator
│   ├── reply_detector.py    # Detect threads awaiting reply
│   ├── gog_wrapper.py       # Thin wrapper over gog CLI
│   └── notifier.py          # Telegram/OpenClaw notifications
├── config/
│   ├── rules.json           # All classification rules
│   ├── whitelist.json       # Business-critical senders
│   ├── finance.json         # Financial senders
│   ├── dev.json             # Dev/sys senders
│   ├── promo.json           # Marketing/promo senders
│   ├── updates.json         # Non-critical update senders
│   └── labels.json          # Gmail label → local name mapping
├── docs/
│   ├── prd.md               # This file
│   └── setup.md             # Installation & auth guide
├── tasks.md                 # Implementation roadmap
├── requirements.txt
├── .env.example
└── README.md
```

### 4.1 Dependencias

- Python 3.11+
- `gog` CLI (autenticado con marcogll.im@gmail.com)
- `jq` (para parsing seguro de JSON de gog)
- `python-dotenv` (config)
- `requests` (notificaciones Telegram opcional)
- `schedule` o `cron` para ejecución periódica

### 4.2 Flujo de Ejecución

```
main.py run [--mode classify|clean|digest|all]

1. Fetch unread + recent emails (últimas 24h) via gog
2. For each email:
   a. Extract sender, subject, labels, date, threadId
   b. Run classifier → assign local label
   c. Apply Gmail label via gog
   d. If matches auto-archive rule → archive
3. Run reply_detector on threads with "awaiting" keywords
4. If mode=digest or --digest flag:
   a. Aggregate stats
   b. Generate Markdown
   c. Send to Telegram (optional)
5. Log actions to `logs/YYYY-MM-DD.log`
```

---

## 5. No-Goals (Qué NO hace)

- ❌ No usa modelos de lenguaje (GPT, Claude, etc.) para clasificar
- ❌ No envía emails automáticamente (solo organiza)
- ❌ No modifica el contenido de los emails
- ❌ No almacena copias locales de emails (solo metadatos)
- ❌ No requiere servidor/cloud — corre local en la máquina de Marco

---

## 6. Métricas de Éxito

| Métrica | Baseline (ahora) | Target |
|---|---|---|
| Unread ratio | 70% | < 20% |
| Important emails missed | ~?/semana | 0 |
| Time spent organizando inbox | ~10 min/día | < 1 min/día (solo revisar digest) |
| Manual archive de ruido | ~5-10/día | 0 (automático) |

---

## 7. Roadmap

| Fase | Feature | Esfuerzo |
|---|---|---|
| M1 | `classifier.py` + `rules.json` MVP | 1 día |
| M2 | `cleaner.py` + auto-archive | ½ día |
| M3 | `digest.py` + Telegram notifier | ½ día |
| M4 | `reply_detector.py` | ½ día |
| M5 | Cron setup + logs rotativos | ½ día |
| M6 | Polish: tests, docs, packaging | 1 día |

**Total estimado:** 4 días de trabajo.

---

## 8. Configuración de Reglas (Ejemplo)

`config/rules.json`:

```json
{
  "version": "1.0",
  "rules": [
    {
      "id": "business-whitelist",
      "priority": 1,
      "match": "sender_in_list",
      "list": "whitelist",
      "label": "💼 Action-Required",
      "actions": ["label", "notify_digest"]
    },
    {
      "id": "meeting-keywords",
      "priority": 2,
      "match": "subject_contains",
      "keywords": ["agendar", "reunión", "meeting", "calendly", "zoom", "llamada"],
      "label": "🗓️ Meeting",
      "actions": ["label"]
    },
    {
      "id": "finance-invoice",
      "priority": 4,
      "match": "subject_contains",
      "keywords": ["invoice", "payment", "receipt", "factura", "pago", "confirmado"],
      "label": "💰 Finance",
      "actions": ["label"]
    },
    {
      "id": "2fa-codes",
      "priority": 9,
      "match": "subject_contains",
      "keywords": ["code:", "verification", "OTP", "security code", "código de verificación"],
      "label": "🔐 2FA",
      "actions": ["label", "auto_archive_after_hours:6"]
    }
  ]
}
```

---

## 9. Seguridad & Privacidad

- Todo corre localmente en la máquina de Marco (Umbrel)
- No se envían datos de emails a servicios externos (salvo notificación de digest a Telegram, que solo incluye metadatos: remitente + asunto)
- `gog` ya está autenticado con OAuth — se usa ese token existente
- Logs locales no incluyen cuerpo de emails, solo sender/subject/acción

---

*PRD v1.0 — 2026-05-28*
*Autor: Talia (Staff of Soul 23)*
