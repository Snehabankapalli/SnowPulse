# ❄ SnowPulse

<p align="center">
  <img src="demo.svg" alt="SnowPulse demo" width="700"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.8%2B-blue?style=flat-square&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/snowflake-connector-29B5E8?style=flat-square&logo=snowflake&logoColor=white"/>
  <img src="https://img.shields.io/badge/Claude%20Code-status%20bar-7dcfff?style=flat-square"/>
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square"/>
</p>

<p align="center">
  <b>Real-time Snowflake status bar for your terminal and Claude Code.</b><br/>
  Warehouse status, daily credits, and running queries — live, without leaving your editor.
</p>

---

## What it shows

```
❄ COMPUTE_WH ● │ Credits ━━━━╌╌ 18.4/100cr │ 2 running
```

| Metric | Detail |
|---|---|
| Warehouse status | Running / Suspended / Resuming with live color indicator |
| Credits used today | Progress bar when limit is set, raw number otherwise |
| Running queries | Only shown when queries are actively executing |
| Stale data warning | ⚠ indicator if Snowflake is unreachable |

---

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/Snehabankapalli/snowpulse/main/install.sh | sh
```

Then run setup:

```sh
snowpulse --setup
```

---

## Claude Code integration

Add to `~/.claude/settings.json`:

```json
{
  "statusLine": {
    "command": "python3 ~/.snowpulse/snowpulse_status.py",
    "intervalMs": 30000
  }
}
```

The status bar refreshes every 30 seconds. Warehouse status is cached for 15s, credits for 5 minutes.

---

## Shell prompt integration

Add to `~/.zshrc`:

```zsh
RPROMPT='$(snowpulse)'
```

---

## Commands

```sh
snowpulse                    # Output status line (default)
snowpulse --dashboard        # Full-screen live dashboard
snowpulse --setup            # First-time configuration
snowpulse --theme ocean      # Set colour theme
snowpulse --text-color cyan  # Set label colour
snowpulse --show-themes      # Preview all themes
snowpulse --show-colors      # Preview text colour options
snowpulse --config           # Show current settings
```

---

## Themes

| Theme | Colors |
|---|---|
| `default` | Classic green → yellow → red |
| `ocean` | Cool cyan → blue → magenta |
| `sunset` | Warm yellow → orange → red |
| `ember` | Gold → hot orange → bright red |
| `frost` | Icy cyan → steel blue → white |
| `neon` | Vivid green → yellow → red |
| `candy` | Hot pink → purple → bright cyan |
| `mono` | Minimal greyscale |

---

## Authentication

SnowPulse supports three auth methods:

**Password** (quickest to set up)
```json
{ "password": "your_password" }
```

**Key pair** (recommended for production)
```json
{
  "private_key_path": "~/.snowflake/rsa_key.p8",
  "private_key_passphrase": "optional"
}
```

**SSO / browser**
```json
{ "authenticator": "externalbrowser" }
```

---

## Configuration reference

| Key | Default | Description |
|---|---|---|
| `account` | required | Snowflake account identifier |
| `user` | required | Username |
| `warehouse` | required | Warehouse to monitor |
| `database` | optional | Default database |
| `theme` | `default` | Colour theme for progress bars |
| `text_color` | `white` | Label and text colour |
| `credit_limit` | none | Daily credit limit (enables progress bar) |
| `dashboard_refresh` | `15` | Dashboard refresh interval in seconds |

Config lives at `~/.snowpulse/config.json`. Never commit this file — it contains credentials.

---

## How caching works

SnowPulse caches results in `~/.snowpulse/cache.json` so the status bar responds instantly:

| Data | Cache TTL |
|---|---|
| Warehouse status | 15 seconds |
| Running queries | 30 seconds |
| Credits used today | 5 minutes |

When Snowflake is unreachable, stale cached data is shown with a ⚠ indicator so your workflow is never blocked.

---

## Requirements

- Python 3.8+
- `snowflake-connector-python` (installed automatically)
- Snowflake account with `USAGE` on the warehouse and `SELECT` on `SNOWFLAKE.ACCOUNT_USAGE`

---

## Built by

Sneha Bankapalli — Senior Data Engineer
[GitHub](https://github.com/Snehabankapalli) · [LinkedIn](https://www.linkedin.com/in/sneha2095/)
