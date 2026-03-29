#!/usr/bin/env python3
"""
SnowPulse - Real-time Snowflake status bar for your terminal and Claude Code.
Author: Sneha Bankapalli
GitHub: https://github.com/Snehabankapalli/SnowPulse
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import snowflake.connector

    HAS_SNOWFLAKE = True
except ImportError:
    HAS_SNOWFLAKE = False

# ── Paths ──────────────────────────────────────────────────────────────────────
CONFIG_DIR = Path.home() / ".snowpulse"
CONFIG_FILE = CONFIG_DIR / "config.json"
CACHE_FILE = CONFIG_DIR / "cache.json"

# ── ANSI helpers ───────────────────────────────────────────────────────────────
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

COLORS = {
    "white": "\033[37m",
    "bright_white": "\033[97m",
    "cyan": "\033[36m",
    "blue": "\033[34m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "magenta": "\033[35m",
    "red": "\033[31m",
    "orange": "\033[38;5;208m",
    "violet": "\033[38;5;135m",
    "pink": "\033[38;5;199m",
    "dim": "\033[2;37m",
    "default": "\033[39m",
    "none": "",
}

THEMES = {
    "default": {
        "low": "\033[32m",
        "mid": "\033[33m",
        "high": "\033[31m",
        "label": "Classic green → yellow → red",
    },
    "ocean": {
        "low": "\033[36m",
        "mid": "\033[34m",
        "high": "\033[35m",
        "label": "Cool cyan → blue → magenta",
    },
    "sunset": {
        "low": "\033[33m",
        "mid": "\033[38;5;208m",
        "high": "\033[31m",
        "label": "Warm yellow → orange → red",
    },
    "ember": {
        "low": "\033[33m",
        "mid": "\033[38;5;208m",
        "high": "\033[91m",
        "label": "Gold → hot orange → bright red",
    },
    "frost": {
        "low": "\033[96m",
        "mid": "\033[34m",
        "high": "\033[97m",
        "label": "Icy cyan → steel blue → white",
    },
    "neon": {
        "low": "\033[92m",
        "mid": "\033[93m",
        "high": "\033[91m",
        "label": "Vivid green → yellow → red",
    },
    "candy": {
        "low": "\033[38;5;199m",
        "mid": "\033[35m",
        "high": "\033[96m",
        "label": "Hot pink → purple → bright cyan",
    },
    "mono": {
        "low": "\033[37m",
        "mid": "\033[37m",
        "high": "\033[37m",
        "label": "Minimal greyscale",
    },
}

WAREHOUSE_STATUS = {
    "STARTED": ("●", "\033[32m", "Running"),
    "RUNNING": ("●", "\033[32m", "Running"),
    "SUSPENDED": ("○", "\033[33m", "Suspended"),
    "RESIZING": ("◐", "\033[36m", "Resizing"),
    "RESUMING": ("◑", "\033[36m", "Resuming"),
    "SUSPENDING": ("◑", "\033[33m", "Suspending"),
    "UNKNOWN": ("?", "\033[37m", "Unknown"),
}

# Cache TTLs in seconds
TTL_WAREHOUSE = 15
TTL_CREDITS = 300
TTL_QUERIES = 30


# ── Config & Cache ─────────────────────────────────────────────────────────────


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        return {}
    with open(CONFIG_FILE) as f:
        return json.load(f)


def save_config(config: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def load_cache() -> dict:
    if not CACHE_FILE.exists():
        return {}
    try:
        with open(CACHE_FILE) as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def save_cache(cache: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=2)


# ── Snowflake connection ───────────────────────────────────────────────────────


def build_conn_params(config: dict) -> dict:
    """Build Snowflake connection params from config."""
    params = {
        "account": config.get("account", ""),
        "user": config.get("user", ""),
        "login_timeout": 8,
        "network_timeout": 8,
    }
    if config.get("warehouse"):
        params["warehouse"] = config["warehouse"]
    if config.get("database"):
        params["database"] = config["database"]

    # Auth: key pair > password > SSO
    if config.get("private_key_path"):
        try:
            from cryptography.hazmat.backends import default_backend
            from cryptography.hazmat.primitives.serialization import (
                Encoding,
                NoEncryption,
                PrivateFormat,
                load_pem_private_key,
            )

            passphrase = config.get("private_key_passphrase")
            with open(config["private_key_path"], "rb") as kf:
                p_key = load_pem_private_key(
                    kf.read(),
                    password=passphrase.encode() if passphrase else None,
                    backend=default_backend(),
                )
            params["private_key"] = p_key.private_bytes(
                Encoding.DER, PrivateFormat.PKCS8, NoEncryption()
            )
        except Exception as exc:
            raise RuntimeError(f"Key pair auth failed: {exc}") from exc
    elif config.get("authenticator") == "externalbrowser":
        params["authenticator"] = "externalbrowser"
    elif config.get("password"):
        params["password"] = config["password"]
    else:
        raise RuntimeError("No auth configured. Run: snowpulse --setup")

    return params


def fetch_snowflake_data(config: dict, cache: dict) -> tuple[dict, str | None]:
    """
    Refresh stale cache entries from Snowflake.
    Returns (updated_cache, error_message_or_None).
    """
    if not HAS_SNOWFLAKE:
        return cache, "snowflake-connector-python not installed. Run: pip install snowflake-connector-python"

    if not config.get("account") or not config.get("user"):
        return cache, "Not configured. Run: snowpulse --setup"

    now = time.time()
    needs_warehouse = not cache.get("warehouse_ts") or now - cache["warehouse_ts"] > TTL_WAREHOUSE
    needs_credits = not cache.get("credits_ts") or now - cache["credits_ts"] > TTL_CREDITS
    needs_queries = not cache.get("queries_ts") or now - cache["queries_ts"] > TTL_QUERIES

    if not any([needs_warehouse, needs_credits, needs_queries]):
        return cache, None

    try:
        conn_params = build_conn_params(config)
        conn = snowflake.connector.connect(**conn_params)
        cur = conn.cursor()

        if needs_warehouse:
            cur.execute("SHOW WAREHOUSES")
            cols = [d[0].lower() for d in cur.description]
            rows = [dict(zip(cols, row)) for row in cur.fetchall()]
            wh_target = config.get("warehouse", "").upper()
            match = next(
                (r for r in rows if r.get("name", "").upper() == wh_target),
                rows[0] if rows else {},
            )
            cache["warehouse_name"] = match.get("name", "N/A")
            cache["warehouse_state"] = match.get("state", "UNKNOWN").upper()
            cache["warehouse_size"] = match.get("size", "")
            cache["warehouse_ts"] = now

        if needs_credits:
            cur.execute(
                """
                SELECT COALESCE(SUM(CREDITS_USED), 0)
                FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
                WHERE START_TIME >= CURRENT_DATE
                """
            )
            row = cur.fetchone()
            cache["credits_today"] = float(row[0]) if row else 0.0
            cache["credits_ts"] = now

        if needs_queries:
            cur.execute(
                """
                SELECT COUNT(*)
                FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY(
                    END_TIME_RANGE_START => DATEADD('minute', -2, CURRENT_TIMESTAMP()),
                    RESULT_LIMIT => 50
                ))
                WHERE EXECUTION_STATUS = 'RUNNING'
                """
            )
            row = cur.fetchone()
            cache["running_queries"] = int(row[0]) if row else 0
            cache["queries_ts"] = now

        cur.close()
        conn.close()
        save_cache(cache)
        return cache, None

    except Exception as exc:
        save_cache(cache)
        return cache, str(exc)


# ── Rendering ──────────────────────────────────────────────────────────────────


def make_bar(pct: float, width: int = 8, theme_colors: dict | None = None) -> str:
    """Render a colored progress bar."""
    tc = theme_colors or THEMES["default"]
    filled = max(0, min(width, round(pct / 100 * width)))
    empty = width - filled

    if pct < 50:
        color = tc["low"]
    elif pct < 80:
        color = tc["mid"]
    else:
        color = tc["high"]

    return f"{color}{'━' * filled}{DIM}{'╌' * empty}{RESET}"


def render_status_line(config: dict, cache: dict, error: str | None = None) -> str:
    """Render the one-line status bar output."""
    theme = THEMES.get(config.get("theme", "default"), THEMES["default"])
    tc = COLORS.get(config.get("text_color", "white"), COLORS["white"])
    sep = f" {tc}│{RESET} "

    parts = []

    # ── Snowflake icon
    parts.append(f"{COLORS['cyan']}{BOLD}❄{RESET}")

    # ── Warehouse
    wh_name = cache.get("warehouse_name") or config.get("warehouse") or "N/A"
    wh_state = cache.get("warehouse_state", "UNKNOWN")
    icon, icon_color, _ = WAREHOUSE_STATUS.get(wh_state, WAREHOUSE_STATUS["UNKNOWN"])
    parts.append(f"{tc}{BOLD}{wh_name}{RESET} {icon_color}{icon}{RESET}")

    # ── Credits
    credits = cache.get("credits_today", 0.0)
    credit_limit = config.get("credit_limit")
    if credit_limit:
        pct = min(100, credits / credit_limit * 100)
        bar = make_bar(pct, width=6, theme_colors=theme)
        parts.append(f"{tc}Credits{RESET} {bar} {tc}{credits:.1f}/{credit_limit}cr{RESET}")
    else:
        parts.append(f"{tc}Credits {BOLD}{credits:.1f}cr{RESET}")

    # ── Running queries (only show if >0)
    running = cache.get("running_queries", 0)
    if running > 0:
        parts.append(f"{COLORS['yellow']}{BOLD}{running} running{RESET}")

    # ── Stale data warning
    if error:
        parts.append(f"{COLORS['red']}⚠ stale{RESET}")

    return sep.join(parts)


# ── CLI commands ───────────────────────────────────────────────────────────────


def cmd_setup(config: dict) -> None:
    """Interactive first-time setup wizard."""
    import getpass

    print(f"\n{COLORS['cyan']}{BOLD}❄  SnowPulse Setup{RESET}\n")

    fields = [
        ("account", "Snowflake account identifier (e.g. xyz12345.us-east-1)"),
        ("user", "Username"),
        ("warehouse", "Default warehouse name"),
        ("database", "Default database (Enter to skip)"),
    ]
    for key, label in fields:
        current = config.get(key, "")
        suffix = f" [{current}]" if current else ""
        val = input(f"  {label}{suffix}: ").strip()
        if val:
            config[key] = val

    print(f"\n  {BOLD}Auth method:{RESET}")
    print("  1. Password")
    print("  2. Key pair (recommended for production)")
    print("  3. SSO / browser")
    choice = input("  Choose [1]: ").strip() or "1"

    if choice == "2":
        config["private_key_path"] = input("  Path to private key (.p8): ").strip()
        pp = getpass.getpass("  Passphrase (Enter if none): ")
        if pp:
            config["private_key_passphrase"] = pp
        config.pop("password", None)
        config.pop("authenticator", None)
    elif choice == "3":
        config["authenticator"] = "externalbrowser"
        config.pop("password", None)
        config.pop("private_key_path", None)
    else:
        config["password"] = getpass.getpass("  Password: ")
        config.pop("private_key_path", None)
        config.pop("authenticator", None)

    limit_str = input("\n  Daily credit limit (Enter to skip): ").strip()
    if limit_str:
        try:
            config["credit_limit"] = float(limit_str)
        except ValueError:
            print("  Invalid number — skipping credit limit.")

    save_config(config)
    print(f"\n  {COLORS['green']}Config saved to {CONFIG_FILE}{RESET}")
    print(f"  Run {BOLD}snowpulse{RESET} to test your connection.\n")


def cmd_show_themes() -> None:
    """Print all themes with sample bars."""
    print(f"\n{BOLD}SnowPulse themes:{RESET}\n")
    sample = [("Credits", 35), ("Queries", 70), ("Limit", 90)]
    for name, meta in THEMES.items():
        label = meta["label"]
        bars = "  ".join(f"{make_bar(pct, width=6, theme_colors=meta)} {lbl}" for lbl, pct in sample)
        print(f"  {BOLD}{name:<10}{RESET} {DIM}{label:<35}{RESET}  {bars}")
    print()


def cmd_show_colors() -> None:
    """Print all text colour options with samples."""
    print(f"\n{BOLD}Text colours:{RESET}\n")
    for name, code in COLORS.items():
        sample = f"{code}Session 42% | Credits 1.8cr{RESET}"
        print(f"  {code}{BOLD}{name:<14}{RESET} {sample}")
    print(f"\n  Current: {BOLD}{load_config().get('text_color', 'white')}{RESET}\n")


def cmd_show_config(config: dict) -> None:
    """Print current config summary."""
    print(f"\n{COLORS['cyan']}{BOLD}❄  SnowPulse Config{RESET}\n")
    display = {
        "Account": config.get("account", "(not set)"),
        "User": config.get("user", "(not set)"),
        "Warehouse": config.get("warehouse", "(not set)"),
        "Database": config.get("database", "(not set)"),
        "Theme": config.get("theme", "default"),
        "Text colour": config.get("text_color", "white"),
        "Credit limit": config.get("credit_limit", "(none)"),
        "Auth": (
            "key pair"
            if config.get("private_key_path")
            else "sso" if config.get("authenticator") else "password"
        ),
    }
    for key, val in display.items():
        print(f"  {key:<16} {BOLD}{val}{RESET}")
    print()


def cmd_dashboard(config: dict, cache: dict) -> None:
    """Full-screen terminal dashboard (auto-refreshes)."""
    import shutil

    refresh = config.get("dashboard_refresh", 15)
    print(f"\n{DIM}SnowPulse dashboard — refreshing every {refresh}s. Ctrl+C to exit.{RESET}\n")

    while True:
        cache, error = fetch_snowflake_data(config, cache)
        width = shutil.get_terminal_size((80, 20)).columns
        now_str = datetime.now().strftime("%H:%M:%S")

        wh_name = cache.get("warehouse_name", config.get("warehouse", "N/A"))
        wh_state = cache.get("warehouse_state", "UNKNOWN")
        wh_size = cache.get("warehouse_size", "")
        icon, icon_color, state_label = WAREHOUSE_STATUS.get(wh_state, WAREHOUSE_STATUS["UNKNOWN"])
        credits = cache.get("credits_today", 0.0)
        running = cache.get("running_queries", 0)
        credit_limit = config.get("credit_limit")
        theme = THEMES.get(config.get("theme", "default"), THEMES["default"])

        print("\033[H\033[J", end="")  # clear screen
        print(f"{COLORS['cyan']}{BOLD}❄  SnowPulse{RESET}  {DIM}{now_str}{RESET}")
        print("─" * min(50, width))
        print(f"\n  Warehouse    {BOLD}{wh_name}{RESET}  {wh_size}")
        print(f"  Status       {icon_color}{icon} {state_label}{RESET}")
        print()

        if credit_limit:
            pct = min(100, credits / credit_limit * 100)
            bar = make_bar(pct, width=20, theme_colors=theme)
            print(f"  Credits      {bar}  {BOLD}{credits:.2f}{RESET} / {credit_limit} cr  ({pct:.1f}%)")
        else:
            print(f"  Credits      {BOLD}{credits:.2f} cr{RESET}  today")

        print(f"\n  Running      {BOLD}{running}{RESET} quer{'y' if running == 1 else 'ies'}")

        if error:
            print(f"\n  {COLORS['red']}⚠  {error[:60]}{RESET}")

        print(f"\n{DIM}Next refresh in {refresh}s — Ctrl+C to exit{RESET}")

        try:
            time.sleep(refresh)
        except KeyboardInterrupt:
            print(f"\n{DIM}Goodbye.{RESET}\n")
            break


# ── Entry point ────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SnowPulse — Real-time Snowflake status bar",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  snowpulse                    Output one-line status (use in Claude Code statusLine)
  snowpulse --dashboard        Full-screen live dashboard
  snowpulse --setup            First-time configuration wizard
  snowpulse --theme ocean      Set colour theme
  snowpulse --text-color cyan  Set label/text colour
  snowpulse --show-themes      Preview all themes
  snowpulse --show-colors      Preview all text colours
  snowpulse --config           Show current settings
        """,
    )
    parser.add_argument("--setup", action="store_true", help="Run first-time setup wizard")
    parser.add_argument("--config", action="store_true", help="Show current configuration")
    parser.add_argument("--theme", metavar="NAME", help="Set colour theme")
    parser.add_argument("--text-color", metavar="NAME", help="Set text/label colour")
    parser.add_argument("--show-themes", action="store_true", help="Preview all colour themes")
    parser.add_argument("--show-colors", action="store_true", help="Preview all text colours")
    parser.add_argument("--dashboard", action="store_true", help="Full-screen live dashboard")
    args = parser.parse_args()

    config = load_config()

    if args.setup:
        cmd_setup(config)
        return

    if args.config:
        cmd_show_config(config)
        return

    if args.show_themes:
        cmd_show_themes()
        return

    if args.show_colors:
        cmd_show_colors()
        return

    if args.theme:
        if args.theme not in THEMES:
            print(f"Unknown theme '{args.theme}'. Available: {', '.join(THEMES)}")
            sys.exit(1)
        config["theme"] = args.theme
        save_config(config)
        print(f"Theme set to {BOLD}{args.theme}{RESET} — {THEMES[args.theme]['label']}")
        return

    if args.text_color:
        if args.text_color not in COLORS:
            print(f"Unknown colour '{args.text_color}'. Available: {', '.join(COLORS)}")
            sys.exit(1)
        config["text_color"] = args.text_color
        save_config(config)
        c = COLORS[args.text_color]
        print(f"Text colour: {c}{BOLD}{args.text_color}{RESET}")
        return

    # ── Default: output status line (used by Claude Code / shell prompt)
    cache = load_cache()

    if args.dashboard:
        cmd_dashboard(config, cache)
        return

    cache, error = fetch_snowflake_data(config, cache)
    print(render_status_line(config, cache, error=error))


if __name__ == "__main__":
    main()
