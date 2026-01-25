#!/bin/bash
# Marvin Auto-Install for RPi
# Usage: curl -L <url> | bash

set -e

GREEN='\033[0;32m'
NC='\033[0m'

echo -e "${GREEN}Starting Marvin Auto-Install...${NC}"

# 1. Install Dependencies
echo "Installing dependencies..."
sudo apt-get update
sudo apt-get install -y git tmux python3 curl nodejs npm

# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env" || true

# 2. Install Claude Code
echo "Installing Claude Code..."
sudo npm install -g @anthropic-ai/claude-code

# 3. Clone Repository
TARGET_DIR="$HOME/marvin-template"
REPO_URL="${REPO_URL:-https://github.com/goggledefogger/raspberry-marvin.git}"

if [ -d "$TARGET_DIR" ]; then
    echo "Directory exists, pulling latest..."
    cd "$TARGET_DIR" && git pull
else
    git clone "$REPO_URL" "$TARGET_DIR"
fi

# 5. Setup Systemd Service (Input Server)
echo "Setting up Systemd Service..."
SERVICE_FILE="/etc/systemd/system/marvin-input.service"
CURRENT_USER="${USER}"
USER_HOME="${HOME}"
REPO_DIR="${USER_HOME}/marvin-template"
UV_BIN="${USER_HOME}/.local/bin/uv"

# Verify uv exists (it should, we just installed it)
if [ ! -f "$UV_BIN" ]; then
    UV_BIN=$(which uv || echo "")
fi

sudo bash -c "cat > $SERVICE_FILE" <<EOF
[Unit]
Description=Marvin Input Server
After=network.target network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=$REPO_DIR
Environment="PATH=${USER_HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=$UV_BIN run ${REPO_DIR}/.marvin/scripts/input_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable marvin-input.service
sudo systemctl restart marvin-input.service

echo -e "${GREEN}Service 'marvin-input' installed and started!${NC}"


# 5. Setup Token and Alias (Already done by setup.sh, but let's remind)
echo -e "${GREEN}Installation Complete!${NC}"
echo "Run 'marvin-remote' to start."
