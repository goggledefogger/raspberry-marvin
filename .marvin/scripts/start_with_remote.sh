#!/bin/bash

# Configuration
TMUX_SESSION="marvin-session"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INPUT_SERVER="$SCRIPT_DIR/input_server.py"
TOKEN_FILE="$HOME/.marvin/remote_token"

# Colors
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${CYAN}Starting Marvin with Remote Input Support...${NC}"

# Check requirements
if ! command -v tmux &> /dev/null; then
    echo -e "${RED}Error: tmux is required.${NC}"
    exit 1
fi
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: python3 is required.${NC}"
    exit 1
fi

# Ensure .marvin dir exists
mkdir -p "$HOME/.marvin"

# Generate or Load Token
if [[ -f "$TOKEN_FILE" ]]; then
    export MARVIN_REMOTE_TOKEN=$(cat "$TOKEN_FILE")
else
    # Generate random hex token
    if command -v openssl &> /dev/null; then
        TOKEN=$(openssl rand -hex 16)
    else
        # Fallback if openssl missing
        TOKEN=$(head -c 16 /dev/urandom | xxd -p)
    fi
    echo "$TOKEN" > "$TOKEN_FILE"
    export MARVIN_REMOTE_TOKEN="$TOKEN"
    chmod 600 "$TOKEN_FILE"
fi

# Get IP Address (works on Mac and Linux usually)
get_ip() {
    if [[ "$OSTYPE" == "darwin"* ]]; then
        ipconfig getifaddr en0 2>/dev/null || echo "localhost"
    else
        hostname -I | awk '{print $1}' 2>/dev/null || echo "localhost"
    fi
}
IP_ADDR=$(get_ip)

# Start Input Server
echo -e "${GREEN}Starting Input Server...${NC}"
python3 "$INPUT_SERVER" > /dev/null 2>&1 &
SERVER_PID=$!

# Function to verify server
verify_server() {
    sleep 1
    if ! kill -0 $SERVER_PID 2>/dev/null; then
        echo -e "${RED}Input Server failed to start.${NC}"
        exit 1
    fi
}
verify_server

# Display Connection Info
echo ""
echo -e "${YELLOW}=================================================${NC}"
echo -e "${YELLOW} REMOTE ACCESS ENABLED ${NC}"
echo -e "${YELLOW}=================================================${NC}"
echo -e "Connect from your phone/browser at:"
echo -e "${CYAN}http://${IP_ADDR}:5000/?token=${MARVIN_REMOTE_TOKEN}${NC}"
echo -e "${YELLOW}=================================================${NC}"
echo ""

# Cleanup
cleanup() {
    echo -e "\n${CYAN}Shutting down...${NC}"
    kill $SERVER_PID 2>/dev/null
    echo "Input Server stopped."
}
trap cleanup EXIT

# Start Tmux Session
echo -e "${GREEN}Starting Tmux Session '$TMUX_SESSION'...${NC}"
echo "Press <Prefix> + d to detach (keep running) or type 'exit' to close."
sleep 2

if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
    tmux attach-session -t "$TMUX_SESSION"
else
    tmux new-session -s "$TMUX_SESSION" "claude"
fi
