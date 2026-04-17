# SnowPulse Architecture

SnowPulse is a Snowflake status bar for terminals and Claude Code. A single Python script polls Snowflake `ACCOUNT_USAGE` views and active query metadata, then prints a compact one-line status string suitable for a shell prompt, tmux status bar, or Claude Code statusline.

## Goals

- Zero-config install for a single Snowflake account
- Sub-second render for shell prompt use
- Lightweight queries only, avoids warehouse auto-resume
- Safe defaults when credentials or network are unavailable

## High Level Data Flow

```mermaid
flowchart LR
    A[Terminal / Claude Code statusline] -->|invokes every N seconds| B[snowpulse_status.py]
    B -->|read config| C[~/.snowpulse/config.json]
    B -->|snowflake-connector-python| D[(Snowflake)]
    D -->|ACCOUNT_USAGE, SHOW WAREHOUSES, INFORMATION_SCHEMA| B
    B -->|render 1-line string| A
```

## Query Strategy

SnowPulse issues three small, independent queries per refresh. Queries are cached in memory with per-metric TTLs so that the status bar stays fast even when polled every second.

```mermaid
flowchart TB
    R[Refresh tick] --> W[Warehouse state query]
    R --> Q[Active queries query]
    R --> C[Credit usage query]
    W -->|SHOW WAREHOUSES LIKE| WR[state, size, auto_suspend]
    Q -->|INFORMATION_SCHEMA.QUERY_HISTORY, EXECUTION_STATUS = RUNNING| QR[running count, longest runtime]
    C -->|ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY today| CR[credits consumed today]
    WR --> M[Merge and format status line]
    QR --> M
    CR --> M
    M --> O[stdout: WH:XS running:2 credits:14.3]
```

Each query path is isolated. A failure in one path falls back to a dim placeholder so the status line never crashes the parent shell or Claude Code session.

## Config Loading

```mermaid
flowchart LR
    S[Start] --> E{SNOWFLAKE_* env vars set?}
    E -->|yes| U[Use env vars]
    E -->|no| F{~/.snowpulse/config.json exists?}
    F -->|yes| J[Load JSON config]
    F -->|no| D[Use built-in defaults, emit warning]
    U --> V[Validate required keys]
    J --> V
    D --> V
    V -->|ok| R[Run]
    V -->|missing| X[Print dim 'snowpulse: not configured' and exit 0]
```

Precedence order: environment variables, then `~/.snowpulse/config.json`, then built-in defaults. The script never logs secrets and never writes config to disk.

## Tech Stack

| Layer | Choice | Notes |
|---|---|---|
| Runtime | Python 3.9+ | No 3.10+ syntax, runs on default macOS Python |
| Snowflake client | `snowflake-connector-python` | Pure Python driver, handles MFA and key-pair auth |
| Config | JSON at `~/.snowpulse/config.json` | Plain JSON, no schema file required |
| Packaging | Single script + `requirements.txt` | Installed via `./install.sh` |
| Output | ANSI-formatted 1-line string on stdout | Compatible with tmux, zsh prompt, Claude Code statusline |

## File Layout

```
SnowPulse/
  snowpulse_status.py      # Single-file entry point
  config.example.json      # Template config copied to ~/.snowpulse/
  install.sh               # Creates venv, installs deps, copies config
  requirements.txt         # snowflake-connector-python pin
  demo.svg / demo.tape     # vhs-generated terminal demo
```

## Failure Modes

| Failure | Behavior |
|---|---|
| Network timeout | Returns cached value if fresh, otherwise dim placeholder |
| Auth error | Prints `snowpulse: auth` once, suppresses further errors for TTL window |
| Warehouse suspended | Skips active-query probe, shows `WH:SUSPENDED` only |
| Missing config | Exits 0 with `snowpulse: not configured` |

## Extension Points

- Additional metrics can be added as independent query functions that return a tuple of (label, value, severity).
- Renderers can be swapped to produce JSON for Claude Code statusline or plain text for shell prompts.
