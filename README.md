# ❄ SnowPulse

Real-time Snowflake status bar for your terminal and Claude Code.
See warehouse state, active queries, and daily credit usage without leaving your editor.

![SnowPulse demo](./demo.svg)

## Why SnowPulse

Snowflake engineers spend too much time context-switching into Snowsight just to check whether a warehouse is running, whether queries are active, or how much credit has been burned today.

SnowPulse puts that visibility directly in your terminal or Claude Code status line.

## What it shows

```text
❄ COMPUTE_WH ● │ Credits ━━━━╌╌ 18.4/100cr │ 2 running
```

- Warehouse status — Running / Suspended / Resuming with a color indicator
- Credit usage today — Progress bar when a daily credit limit is set
- Running queries — Only shown when queries are actively executing
- Stale-data warning — Shows ⚠ if Snowflake is unreachable and cached data is being used

## Install

### One-line install

```sh
curl -fsSL https://raw.githubusercontent.com/Snehabankapalli/SnowPulse/master/install.sh | sh
```

Then run:

```sh
snowpulse --setup
```

## Claude Code integration

Add this to `~/.claude/settings.json`:

```json
{
  "statusLine": {
    "command": "python3 ~/.snowpulse/snowpulse_status.py",
    "intervalMs": 30000
  }
}
```

SnowPulse refreshes every 30 seconds.

## Shell prompt integration

Add this to `~/.zshrc`:

```zsh
RPROMPT='$(snowpulse)'
```

## Commands

```sh
snowpulse                    # Output status line
snowpulse --dashboard        # Full-screen live dashboard
snowpulse --setup            # First-time configuration
snowpulse --theme ocean      # Set color theme
snowpulse --text-color cyan  # Set label color
snowpulse --show-themes      # Preview all themes
snowpulse --show-colors      # Preview text color options
snowpulse --config           # Show current settings
```

## Authentication

SnowPulse supports three auth methods:

**Password**
```json
{ "password": "your_password" }
```

**Key pair (recommended for production)**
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

## Configuration

Config file location: `~/.snowpulse/config.json`

Key settings:

- `account` — Snowflake account identifier
- `user` — Username
- `warehouse` — Warehouse to monitor
- `database` — Optional default database
- `theme` — Color theme for progress bars
- `text_color` — Label and text color
- `credit_limit` — Optional daily credit limit
- `dashboard_refresh` — Dashboard refresh interval in seconds

## Caching

SnowPulse caches results in `~/.snowpulse/cache.json` so status output stays fast.

- Warehouse status: 15 seconds
- Running queries: 30 seconds
- Credits used today: 5 minutes

If Snowflake is unreachable, SnowPulse shows cached data with a ⚠ indicator.

## Requirements

- Python 3.8+
- `snowflake-connector-python`
- Snowflake account with:
  - `USAGE` on the warehouse
  - `SELECT` on `SNOWFLAKE.ACCOUNT_USAGE`

## Notes

SnowPulse is designed for fast operational visibility.
Warehouse state and active query counts update quickly, while credit usage is based on Snowflake account usage views and may lag behind real-time activity.

## Built by

Sneha Bankapalli — Senior Data Engineer
[GitHub](https://github.com/Snehabankapalli) · [LinkedIn](https://www.linkedin.com/in/sneha2095/)
