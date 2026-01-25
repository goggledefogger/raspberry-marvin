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
sudo raspi-config nonint do_vnc_resolution 1920 1080

echo -e "${GREEN}Desktop & VNC Installed!${NC}"
echo "You can connect via RealVNC Viewer to: marvin-pi.local"
