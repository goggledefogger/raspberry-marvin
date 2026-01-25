#!/bin/bash
set -e

# Configuration
BOOT_VOL_NAME="bootfs" # RPi OS Bookworm usually mounts as bootfs, sometimes boot
ALT_BOOT_VOL_NAME="boot"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GENERATED_DIR="$SCRIPT_DIR/generated"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}Marvin Raspberry Pi Deployer${NC}"
echo "This script configures your SD Card for headless Raspberry Pi OS."
echo ""

# Check dependencies
if ! command -v openssl &> /dev/null; then
    echo -e "${RED}Error: openssl is required for password hashing.${NC}"
    exit 1
fi

# 1. Detect SD Card
echo "Looking for SD Card..."
SD_MOUNT=""
if [ -d "/Volumes/$BOOT_VOL_NAME" ]; then
    SD_MOUNT="/Volumes/$BOOT_VOL_NAME"
elif [ -d "/Volumes/$ALT_BOOT_VOL_NAME" ]; then
    SD_MOUNT="/Volumes/$ALT_BOOT_VOL_NAME"
else
    # Try one last fallback: check for any volume with kernel8.img (common RPi kernel)
    POTENTIAL_MOUNT=$(find /Volumes -maxdepth 2 -name "kernel8.img" 2>/dev/null | head -n 1 | xargs dirname)
    if [ -n "$POTENTIAL_MOUNT" ]; then
        SD_MOUNT="$POTENTIAL_MOUNT"
    fi
fi

if [ -z "$SD_MOUNT" ]; then
    echo -e "${RED}Error: SD Card boot partition not found in /Volumes.${NC}"
    echo "Please ensure your SD card is plugged in and mounted (named 'boot' or 'bootfs')."
    # List volumes to help debug
    echo "Available volumes:"
    ls /Volumes
    exit 1
fi

echo -e "${GREEN}Found SD Card at: $SD_MOUNT${NC}"
echo ""

# 2. Check for Imager Config
if [ ! -f "$SD_MOUNT/userconf.txt" ] && [ ! -f "$SD_MOUNT/firstrun.sh" ]; then
    echo -e "${YELLOW}Warning: It doesn't look like you configured User/Wi-Fi in the Imager.${NC}"
    echo "This script now relies on the Imager for those settings (because RPi OS Bookworm requires it)."
    echo "If you skipped Customisation, your Pi might not connect to Wi-Fi."
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Enable SSH (Always)
echo "Enabling SSH..."
touch "$SD_MOUNT/ssh"

    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Enable SSH (Always)
echo "Enabling SSH..."
touch "$SD_MOUNT/ssh"

# 2.5: Emergency Password Reset
echo ""
echo "Do you want to RESET the user password?"
echo "(Useful if you forgot it or skipped the Imager setup)"
read -p "Reset Password? (y/N) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    # Generate userconf.txt
    # Request Password
    echo -n "Enter new password for user 'marvin': "
    read -s PASSWORD
    echo ""

    # Hash it (Raspberry Pi OS requires OpenSSL SHA-512 hash)
    # userconf.txt format: username:encrypted-password
    # echo 'mypassword' | openssl passwd -6 -stdin
    HASHED_PASS=$(echo -n "$PASSWORD" | openssl passwd -6 -stdin)
    echo "marvin:$HASHED_PASS" > "$SD_MOUNT/userconf.txt"

    echo -e "${GREEN}Password reset! userconf.txt created.${NC}"
fi

# 3. Optional: Configure VNC/Desktop
echo ""
echo "Do you want to install a Desktop Environment & VNC?"
echo "Default is Headless (Text Only). Desktop takes ~15 mins longer to install."
read -p "Install Desktop/VNC? (y/N) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Enabling VNC installation..."
    touch "$SD_MOUNT/.marvin-install-vnc"
else
    # Ensure marker is gone if re-running
    rm -f "$SD_MOUNT/.marvin-install-vnc"
fi

# 4. Copy Installer to SD Card
echo "Copying auto-install.sh to SD Card..."
cp "$SCRIPT_DIR/auto-install.sh" "$SD_MOUNT/"

# Sync to ensure write
sync

    echo -e "${GREEN}Success!${NC}"
    echo "SD Card prepared."
    echo ""
    echo -e "${YELLOW}Next Steps:${NC}"
    echo "1. Eject SD Card and insert into Pi."
    echo "2. Power on and wait 5 minutes."
    echo "3. SSH in: ssh marvin@marvin-pi.local"
    echo "4. Run the installer:"
    echo "   sudo bash /boot/firmware/auto-install.sh"
    echo "   (or /boot/auto-install.sh if that doesn't exist)"

