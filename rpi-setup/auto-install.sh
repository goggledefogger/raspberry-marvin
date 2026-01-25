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
sudo apt-get install -y git tmux python3 python3-pip curl nodejs npm

# 2. Install Claude Code
echo "Installing Claude Code..."
sudo npm install -g @anthropic-ai/claude-code

# 3. Clone Repository
TARGET_DIR="$HOME/marvin-template"
if [ -d "$TARGET_DIR" ]; then
    echo "Directory exists, pulling latest..."
    cd "$TARGET_DIR" && git pull
else
    git clone https://github.com/SterlingChin/marvin-template.git "$TARGET_DIR"
fi

# 4. Run Setup Non-Interactively
echo "Running Marvin Setup..."
cd "$TARGET_DIR"
export MARVIN_HEADLESS=true
export MARVIN_USER_NAME="${USER}" # Use current linux user
export MARVIN_USER_ROLE="Maker"
export MARVIN_PERSONALITY="3"
export MARVIN_GOALS="Run Marvin on Raspberry Pi"

./.marvin/setup.sh

# 5. Setup Token and Alias (Already done by setup.sh, but let's remind)
echo -e "${GREEN}Installation Complete!${NC}"
echo "Run 'marvin-remote' to start."
