# Raspberry Pi "Flash & Go" Setup

This directory contains configuration to set up Marvin automatically on a Raspberry Pi.

## Prerequisites
- A Raspberry Pi (RPi 4 or 5 recommended for best performance with Claude Code).
- A Micro SD Card (16GB+).
- **Raspberry Pi Imager** installed on your computer.

## Instructions


### Quick Start: Generate Configuration
Run the helper script to generate your configuration files:
```bash
./rpi-setup/generate_config.sh
```
This will create a `generated/` folder with your customized `user-data` and `wpa_supplicant.conf`.

### Quick Start: Mac "Flash & Deploy"
The easiest way is to use our **Mac deploy script** which handles everything: Wi-Fi, User Setup, and enabling SSH.

1.  **Flash the OS**:
    - Open **Raspberry Pi Imager**.
## 1. Quick Start

**You need:**
*   A Raspberry Pi (Zero 2 W, 4, or 5)
*   A microSD card
*   A Mac

### Step 1: Flash OS & Configure Wi-Fi
1.  Download [Raspberry Pi Imager](https://www.raspberrypi.com/software/).
2.  Choose OS: **Raspberry Pi OS Lite (64-bit)**.
3.  Choose Storage: Your SD card.
4.  **Click NEXT, then EDIT SETTINGS**:
    *   **Hostname**: `marvin-pi.local`
    *   **Username**: `marvin`
    *   **Password**: [Choose a strong password]
    *   **Wireless LAN**: Enter your Wi-Fi SSID and Password.

### Step 2: Deploy Installer (from Mac)
Run this script on your Mac to copy the installer to the SD card:
```bash
# In this directory
./rpi-setup/deploy_to_sd.sh
```

### Step 3: Boot & Go (on Pi)
1.  Insert SD card into Pi and power up.
2.  Wait ~5-10 minutes for the first boot to finish.
    *   **Automatic Setup**: If you used the `user-data` configuration in Step 1, Marvin will automatically install Claude Code and start the web server for you.
3.  **Manual Fallback (If needed)**:
    If things aren't working, SSH into the Pi (`ssh marvin@marvin-pi.local`) and run:
    ```bash
    sudo bash /boot/firmware/auto-install.sh
    # If that fails: sudo bash /boot/auto-install.sh
    ```
    *This will install Claude Code, VNC (if selected), and start the web server.*

### Step 4: Web Onboarding
1.  Visit **http://marvin-pi.local:5000/onboard** on your Mac.
2.  Set your Name, Role, and Goals.
3.  Click **Save Configuration**.

## 2. Usage

### Chatting with Marvin
Go to **http://marvin-pi.local:5000/** on your Mac.
*   **Input**: Type messages in the box to send them to the Pi.
*   **Output**: See Marvin's replies in the live-scrolling window.

### Manual Mode
SSH into the Pi to run a session manually:
```bash
ssh marvin@marvin-pi.local
marvin
```
*(Or use `marvin-remote` to start the server session manually)*

### Troubleshooting
If `marvin-pi.local` is not found:
- Check your Wi-Fi credentials.
- Try `ssh marvin@raspberrypi.local` (default hostname fallback).
- Connect a monitor and keyboard to debug or run the installer manually.
