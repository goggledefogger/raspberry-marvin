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
if command -v uv &> /dev/null; then
    echo "uv already installed."
else
    echo "Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi

# Ensure uv is in PATH for this session
export PATH="$HOME/.local/bin:$PATH"

# Create symlink for global access (non-interactive shells)
if [ ! -L "/usr/local/bin/uv" ] && [ -f "$HOME/.local/bin/uv" ]; then
    echo "Creating uv symlink..."
    sudo ln -s "$HOME/.local/bin/uv" /usr/local/bin/uv || true
fi

# 2. Install Claude Code
echo "Installing Claude Code..."
sudo npm install -g @anthropic-ai/claude-code

# 3. Clone Repository
TARGET_DIR="$HOME/marvin"
REPO_URL="${REPO_URL:-https://github.com/goggledefogger/raspberry-marvin.git}"

if [ -d "$TARGET_DIR" ]; then
    echo "Directory exists, pulling latest..."
    cd "$TARGET_DIR" && git pull
else
    git clone "$REPO_URL" "$TARGET_DIR"
fi

# 4. Optional: Install VNC/Desktop
# Check both standard locations for the marker file
if [ -f "/boot/.marvin-install-vnc" ] || [ -f "/boot/firmware/.marvin-install-vnc" ]; then
    echo "VNC Installation requested via marker file..."

    # We need to copy the script from the repo we just cloned
    # Scripts are in $TARGET_DIR/rpi-setup/scripts/install-vnc.sh
    VNC_SCRIPT="$TARGET_DIR/rpi-setup/scripts/install-vnc.sh"

    if [ -f "$VNC_SCRIPT" ]; then
        chmod +x "$VNC_SCRIPT"
        # Run it (needs sudo)
        bash "$VNC_SCRIPT"
    else
        echo "Error: VNC script not found at $VNC_SCRIPT"
    fi
else
    echo "Skipping VNC installation (no marker file found)."
fi

# 5. Setup Systemd Service (Input Server)
echo "Setting up Systemd Service..."
SERVICE_FILE="/etc/systemd/system/marvin-input.service"
CURRENT_USER="${USER}"
USER_HOME="${HOME}"
REPO_DIR="${USER_HOME}/marvin"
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
echo -e "${GREEN}Interactive terminal (ttyd) will be available on port 5001.${NC}"


# 6. Setup Alias
if ! grep -q "marvin-remote" "$HOME/.bashrc"; then
    echo "alias marvin-remote='ssh -t localhost tmux attach -t marvin-session'" >> "$HOME/.bashrc"
fi

echo -e "${GREEN}Installation Complete!${NC}"
echo "Connect remotely: http://$(hostname).local:5000"
