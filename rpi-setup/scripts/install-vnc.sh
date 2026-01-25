#!/bin/bash
set -e

GREEN='\033[0;32m'
NC='\033[0m'

echo -e "${GREEN}Installing Desktop Environment & VNC...${NC}"
echo "This may take 10-20 minutes. Please be patient."

# 1. Install Pixel Desktop & VNC
# raspberrypi-ui-mods pulls in the optimized desktop
# realvnc-vnc-server provides the remote access
sudo apt-get update
# Force overwrite and force use of new config files to avoid interactive prompts
sudo apt-get install -y -o Dpkg::Options::="--force-overwrite" -o Dpkg::Options::="--force-confnew" raspberrypi-ui-mods realvnc-vnc-server

# 2. Enable VNC Service
echo "Enabling VNC Service..."
sudo systemctl enable vncserver-x11-serviced.service
sudo systemctl start vncserver-x11-serviced.service

# 3. Enable Desktop Boot (Auto-Login)
# 1 = Console, 2 = Desktop (Auto)
echo "Configuring Auto-Login to Desktop..."
sudo raspi-config nonint do_boot_behaviour B4

# 4. Set VNC Resolution (Headless fallback)
# Often needed if booting without HDMI
echo "Setting Headless Resolution..."
# Force 1920x1080 for VNC
sudo raspi-config nonint do_resolution 2 82 || true  # 1920x1080 60Hz

# 5. Force X11 (Fixes Black Screen / "Failed to start session")
echo "Switching to X11 window manager..."
# W1 = X11, W2 = Wayland
if command -v raspi-config > /dev/null; then
    sudo raspi-config nonint do_wayland W1 || true
fi

echo -e "${GREEN}Desktop & VNC Installed! Rebooting...${NC}"
echo "You can connect via RealVNC Viewer after reboot."

# Cleanup marker
rm -f /boot/.marvin-install-vnc /boot/firmware/.marvin-install-vnc

sudo reboot
