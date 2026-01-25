#!/bin/bash
set -e

GREEN='\033[0;32m'
NC='\033[0m'

echo -e "${GREEN}Resetting Marvin Installation...${NC}"

# 1. Stop Service
if systemctl is-active --quiet marvin-input; then
    echo "Stopping marvin-input service..."
    sudo systemctl stop marvin-input
fi

if systemctl is-enabled --quiet marvin-input; then
    echo "Disabling marvin-input service..."
    sudo systemctl disable marvin-input
fi

# 2. Remove Service File
if [ -f "/etc/systemd/system/marvin-input.service" ]; then
    echo "Removing systemd service file..."
    sudo rm /etc/systemd/system/marvin-input.service
    sudo systemctl daemon-reload
fi

# 3. Kill any lingering tmux sessions
if tmux has-session -t marvin-session 2>/dev/null; then
    echo "Killing tmux session..."
    tmux kill-session -t marvin-session
fi

# 4. Remove Repository
if [ -d "$HOME/marvin-template" ]; then
    echo "Removing marvin-template directory..."
    rm -rf "$HOME/marvin-template"
fi

# 5. Remove State (if outside repo)
if [ -d "$HOME/marvin/state" ]; then
    echo "Removing local state..."
    rm -rf "$HOME/marvin/state"
fi

echo -e "${GREEN}Reset Complete!${NC}"
echo "You can now run: bash /boot/auto-install.sh"
