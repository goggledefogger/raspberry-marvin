#!/bin/bash
set -e

# Directory setup
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_DIR="$SCRIPT_DIR/generated"
TEMPLATE_USER_DATA="$SCRIPT_DIR/user-data"
TEMPLATE_WPA="$SCRIPT_DIR/wpa_supplicant.conf"

# Colors
GREEN='\033[0;32m'
NC='\033[0m'

echo -e "${GREEN}Marvin RPi Configuration Generator${NC}"
echo "This script will generate 'user-data' and 'wpa_supplicant.conf' files"
echo "customized with your Wi-Fi credentials and password."
echo ""

# Check prerequisites
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is required for password hashing."
    exit 1
fi

# 1. Gather Inputs
read -p "Enter Wi-Fi SSID: " WIFI_SSID
read -s -p "Enter Wi-Fi Password: " WIFI_PASSWORD
echo ""
read -s -p "Enter new password for user 'marvin': " USER_PASSWORD
echo ""

if [ -z "$WIFI_SSID" ] || [ -z "$WIFI_PASSWORD" ] || [ -z "$USER_PASSWORD" ]; then
    echo "Error: All fields are required."
    exit 1
fi

echo "Generating configuration..."

# 2. Generate Password Hash
# using openssl to generate SHA-512 crypt hash
PASS_HASH=$(echo -n "$USER_PASSWORD" | openssl passwd -6 -stdin)

# 3. Create Output Directory
mkdir -p "$OUTPUT_DIR"

# 4. Process wpa_supplicant.conf
sed -e "s/YOUR_WIFI_SSID/$WIFI_SSID/g" \
    -e "s/YOUR_WIFI_PASSWORD/$WIFI_PASSWORD/g" \
    "$TEMPLATE_WPA" > "$OUTPUT_DIR/wpa_supplicant.conf"

# 5. Process user-data
# We need to escape special characters in the hash for sed if we use it,
# but python might be safer for file processing too.
# Let's use a minimal python script for replacement to avoid sed delimiter issues with special chars.

python3 -c "
import sys

wifi_ssid = '$WIFI_SSID'
wifi_pass = '$WIFI_PASSWORD'
pass_hash = '$PASS_HASH'

with open('$TEMPLATE_USER_DATA', 'r') as f:
    content = f.read()

content = content.replace('YOUR_WIFI_SSID', wifi_ssid)
content = content.replace('YOUR_WIFI_PASSWORD', wifi_pass)

# Replace the specific passwd line
import re
# Match the line starting with '    passwd:' and replace it
content = re.sub(r'(\s+passwd: ).*', r'\1' + pass_hash, content)

with open('$OUTPUT_DIR/user-data', 'w') as f:
    f.write(content)
"

# Also generate the simple wpa_supplicant.conf just in case user insists on RPi OS (legacy support)
sed -e "s/YOUR_WIFI_SSID/$WIFI_SSID/g" \
    -e "s/YOUR_WIFI_PASSWORD/$WIFI_PASSWORD/g" \
    "$TEMPLATE_WPA" > "$OUTPUT_DIR/wpa_supplicant.conf"

echo -e "${GREEN}Done!${NC}"
echo "Generated files are in: $OUTPUT_DIR"
echo ""
echo "Instructions:"
echo "1. Verify the files in $OUTPUT_DIR"
echo "2. Copy specific files to your SD card depending on your setup method (Check README.md)"
