#!/bin/bash
# SnowPulse installer
# Usage: curl -fsSL https://raw.githubusercontent.com/Snehabankapalli/SnowPulse/master/install.sh | sh

set -e

INSTALL_DIR="$HOME/.snowpulse"
SCRIPT_URL="https://raw.githubusercontent.com/Snehabankapalli/SnowPulse/master/snowpulse_status.py"

CYAN='\033[36m'
BOLD='\033[1m'
GREEN='\033[32m'
RESET='\033[0m'

echo ""
echo "${CYAN}${BOLD}❄  Installing SnowPulse...${RESET}"
echo ""

# Create install directory
mkdir -p "$INSTALL_DIR"

# Download main script
if command -v curl &>/dev/null; then
    curl -fsSL "$SCRIPT_URL" -o "$INSTALL_DIR/snowpulse_status.py"
elif command -v wget &>/dev/null; then
    wget -qO "$INSTALL_DIR/snowpulse_status.py" "$SCRIPT_URL"
else
    echo "Error: curl or wget required."
    exit 1
fi

chmod +x "$INSTALL_DIR/snowpulse_status.py"

# Detect Python
PYTHON=""
for py in python3 python python3.12 python3.11 python3.10; do
    if command -v "$py" &>/dev/null; then
        PYTHON="$py"
        break
    fi
done

if [ -z "$PYTHON" ]; then
    echo "Error: Python 3.8+ required."
    exit 1
fi

echo "  Using Python: $($PYTHON --version)"

# Install snowflake connector
echo "  Installing snowflake-connector-python..."
$PYTHON -m pip install --quiet snowflake-connector-python

# Create snowpulse wrapper command
BIN_DIR="$HOME/.local/bin"
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/snowpulse" << EOF
#!/bin/bash
$PYTHON "$INSTALL_DIR/snowpulse_status.py" "\$@"
EOF
chmod +x "$BIN_DIR/snowpulse"

echo ""
echo "${GREEN}${BOLD}  SnowPulse installed!${RESET}"
echo ""
echo "  ${BOLD}Next steps:${RESET}"
echo ""
echo "  1. Run setup:"
echo "     ${BOLD}snowpulse --setup${RESET}"
echo ""
echo "  2. Add to Claude Code status bar:"
echo "     Edit ${BOLD}~/.claude/settings.json${RESET} and add:"
echo '     "statusLine": {'
echo '       "command": "'"$PYTHON $INSTALL_DIR/snowpulse_status.py"'",'
echo '       "intervalMs": 30000'
echo '     }'
echo ""
echo "  3. Add to your shell prompt (optional):"
echo '     Add to ~/.zshrc or ~/.bashrc:'
echo '     RPROMPT=$(snowpulse)'
echo ""
