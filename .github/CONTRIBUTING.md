# Contributing to SnowPulse

Thanks for your interest in improving SnowPulse. This guide covers local setup, development workflow, code standards, and pull request expectations.

## Local Setup

```bash
git clone https://github.com/Snehabankapalli/SnowPulse.git
cd SnowPulse

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt

mkdir -p ~/.snowpulse
cp config.example.json ~/.snowpulse/config.json
# edit ~/.snowpulse/config.json with your Snowflake account, user, warehouse

./install.sh
```

Verify the install:

```bash
python snowpulse_status.py
# expected output: single-line status string
```

## Development Workflow

1. Create a feature branch from `main`, for example `feat/credit-threshold`.
2. Run the script locally with your own Snowflake account to confirm changes render correctly.
3. Add or update tests if you change parsing, formatting, or config loading.
4. Keep commits small and focused. Prefer descriptive commit bodies over long titles.
5. Open a pull request against `main` with a short summary and a screenshot or terminal recording of the new output.

## Code Standards

- Format with `black` using the repository default line length.
- Lint with `ruff`, fix all warnings before pushing.
- Type hints on all public functions.
- Docstrings on every public function, one line summary plus argument and return descriptions.
- No bare `except:` blocks. Catch specific exceptions and log a helpful message.
- No hardcoded credentials or account identifiers in source.

Run locally:

```bash
black snowpulse_status.py
ruff check snowpulse_status.py
```

## Pull Request Checklist

- [ ] Branch is up to date with `main`
- [ ] `black` and `ruff` pass with no warnings
- [ ] Manual run against a real Snowflake account works
- [ ] README updated if user-facing behavior changed
- [ ] `config.example.json` updated if new config keys were added
- [ ] No secrets, account locators, or user names committed

## Reporting Bugs

Open a GitHub issue with:

- SnowPulse version or commit SHA
- OS and shell (bash, zsh, fish, PowerShell)
- Python version
- Redacted `~/.snowpulse/config.json` (remove account, user, password)
- Exact command run and full output
- Expected behavior vs actual behavior

For suspected Snowflake-side issues, include the query ID if available. Do not paste credentials, tokens, or private query text.

## Security

If you discover a security issue, do not open a public issue. Contact the maintainer through the email on the GitHub profile. Critical fixes are prioritized and released as patch versions.
