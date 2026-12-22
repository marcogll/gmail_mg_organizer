<p align="center">
  <a href="https://soul23.mx">
    <picture>
      <source
        media="(prefers-color-scheme: dark)"
        srcset="https://raw.githubusercontent.com/marcogll/mg_data_storage/refs/heads/main/soul23/logo/soul23_logo_wh.png">
      <source
        media="(prefers-color-scheme: light)"
        srcset="https://raw.githubusercontent.com/marcogll/mg_data_storage/refs/heads/main/soul23/logo/soul23_logo_blk.png">
      <img
        src="https://raw.githubusercontent.com/marcogll/mg_data_storage/refs/heads/main/soul23/logo/soul23_logo_blk.png"
        width="110"
        alt="Soul:23">
    </picture>
  </a>
</p>

<h1 align="center">Gmail MG Organizer</h1>


[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

<p align="center">
  Organización determinística de inbox Gmail mediante reglas JSON. Sin IA, sin ML, sin APIs externas.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3a3a3a?style=flat-square&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/Gmail-3a3a3a?style=flat-square&logo=gmail&logoColor=white">
  <img src="https://img.shields.io/badge/JSON-3a3a3a?style=flat-square&logo=json&logoColor=white">
</p>

---

## Description

Organización determinística del inbox de Gmail mediante reglas JSON: etiquetado y archivado automatizado de correos y digest diario. Sin IA, sin ML y sin APIs externas, vía CLI con Gmail.

## Filosofía del 23

En Soul 23 la eficiencia no es opcional. Este script elimina el ruido del inbox aplicando reglas predecibles: cada email se clasifica por remitente y contenido, el spam operacional se archiva automáticamente, y lo que requiere acción llega al digest diario. Sin cajas negras. Sin modelos de lenguaje. Solo lógica.

---

## Features

| Capacidad | Descripción |
|-----------|-------------|
| **Clasificación** | 12 reglas por prioridad: remitente, keywords en asunto/cuerpo |
| **Labels** | Crea labels en Gmail: `MG-Action-Required`, `MG-Meeting`, `MG-Finance`, etc. |
| **Auto-Archive** | 2FA > 6h, Marketing > 3d, Updates > 1d, Finance confirmado > 7d |
| **Reply Detector** | Detecta "quedo atento", "confirma", "hazme saber" y marca `Needs-Reply` |
| **Daily Digest** | Resumen Markdown enviado a Telegram cada mañana |
| **Dry-Run** | Todo es preview por defecto. Ejecutas cuando estés seguro. |

---

## Quick Start

```bash
# 1. Entrar al repo
cd gmail_mg_organizer

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Verificar gog autenticado
gog auth list

# 4. Crear labels en Gmail (una vez)
# Ver docs/setup.md para el script

# 5. Ejecutar en dry-run (preview seguro)
python src/main.py all --since 24

# 6. Ejecutar en vivo
python src/main.py all --since 24 --no-dry-run
```

---

## Reglas de Clasificación

| Prioridad | Trigger | Label | Auto-Acción |
|-----------|---------|-------|-------------|
| 1 | Remitente en `whitelist.json` | 💼 Action-Required | Notificar digest |
| 2 | Asunto: meeting/agendar/zoom | 🗓️ Meeting | — |
| 3-4 | Remitente/subject = finanzas | 💰 Finance | — |
| 5-6 | Remitente/subject = dev/sys | 🔧 Dev/Sys | — |
| 7 | Subject: 2FA/verification | 🔐 2FA | Archivar > 6h |
| 8-9 | Remitente/subject = promo | 📢 Marketing | Archivar > 3d |
| 10-11 | Remitente/subject = update | 📡 Updates | Archivar > 1d |
| 999 | Default | 📥 Unsorted | — |

Las reglas viven en `config/rules.json`. Las listas de remitentes en `config/*.json`.

---

## Ejemplo de Digest Diario

```
📬 Gmail Digest — Marco
📅 2026-05-28 08:00 UTC
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📥 Nuevos (24h): 12
🤖 Auto-archivados: 8
⚠️ Pendientes de respuesta: 2

💼 Action-Required:
  • [Gaby] Re: Información de pago | Anchor:23
  • [Vanity Partners] Partner Inbound

⚠️ Needs-Reply (esperan tu respuesta):
  • [Gaby] Re: Información de pago | Anchor:23
    ↳ Detectado: "quedo pendiente"

🗓️ Meeting / Agendar:
  • [Calendly] Nueva invitación

📡 Auto-archivados hoy:
  • 4x 📡 Updates
  • 2x 📢 Marketing
  • 2x 🔐 2FA
```

---

## Cron Setup

```bash
# Clasificar + limpiar cada 3 horas
0 */3 * * * cd ~/gmail_mg_organizer && python src/main.py all --since 3 --no-dry-run >> logs/cron.log 2>&1

# Digest diario a las 8 AM Monterrey (13:00 UTC)
0 13 * * * cd ~/gmail_mg_organizer && python src/main.py digest --since 24 --notify >> logs/cron.log 2>&1
```

---

## Estructura

```
gmail_mg_organizer/
├── src/
│   ├── main.py              # Orchestrator
│   ├── classifier.py        # Motor de reglas (sin IA)
│   ├── cleaner.py           # Auto-archive
│   ├── reply_detector.py    # Detecta "quedo atento"
│   ├── digest.py            # Generador de digest Markdown
│   ├── gog_wrapper.py       # Wrapper sobre gog CLI
│   └── notifier.py          # Notificaciones Telegram
├── config/
│   ├── rules.json           # Reglas de clasificación
│   ├── whitelist.json       # Negocio crítico
│   ├── finance.json         # Bancos, Stripe, Canva
│   ├── dev.json             # Fizzy, GitHub, Soul 23
│   ├── promo.json           # Sam's Club, Pinterest
│   └── updates.json         # Google, Microsoft
├── docs/
│   ├── prd.md               # Product Requirements
│   └── setup.md             # Guía completa de instalación
├── logs/                    # Logs diarios
├── tasks.md                 # Roadmap de implementación
├── requirements.txt
├── .env.example
└── README.md
```

---

## Principios de Diseño

1. **Sin IA** — Cada decisión es una regla JSON. Auditable, predecible.
2. **Sin APIs externas** — Solo usa `gog` (OAuth existente de Gmail).
3. **Dry-run por defecto** — Preview antes de ejecutar.
4. **Local only** — Corre en tu máquina. Sin cloud. Sin filtraciones.

---

<p align="center">
  <a href="https://soul23.mx"><strong>Soul 23 · Grupo AlMa del Norte</strong></a>
</p>
