# Raspberry Pi "Flash & Go" Setup

This directory contains configuration to set up Marvin automatically on a Raspberry Pi.

## Prerequisites
- A Raspberry Pi (RPi 4 or 5 recommended for best performance with Claude Code).
- A Micro SD Card (16GB+).
- **Raspberry Pi Imager** installed on your computer.

## Instructions

### Option A: The Robust Way (Recommended for RPi OS)
This method ensures Wi-Fi works on the very first boot using the Imager's built-in feature.

1.  **Insert SD Card** into your computer.
2.  Open **Raspberry Pi Imager**.
3.  **Choose OS**: Select "Raspberry Pi OS (64-bit)".
    *Note: Claude Code requires 64-bit OS support.*
4.  **Choose Storage**: Select your SD Card.
5.  **Click the Gear Icon (Advanced Options)**:
    - **General Tab**:
        - Set Hostname: `marvin-pi`
        - Set Username: `marvin`
        - Set Password: (choose a secure password)
        - **Configure Wireless LAN**: Enter your SSID and Password.
    - **Services Tab**: Enable SSH.
6.  **Flash** the image.
7.  **After Flashing (Auto-Install)**:
    - Re-insert the SD card to mount the `boot` partition.
    - Copy `rpi-setup/auto-install.sh` to the root of the card.
    - *Note:* Without cloud-init, you will need to SSH in once to kick off the script:
      ```bash
      ssh marvin@marvin-pi.local
      curl -L https://raw.githubusercontent.com/SterlingChin/marvin-template/main/rpi-setup/auto-install.sh | bash
      ```

### Option B: Fully Headless (Cloud-Init or wpa_supplicant)
If you want zero manual SSH steps, try these methods.

#### 1. wpa_supplicant (Robust Wi-Fi)
If `Option A` Wi-Fi setup fails or you want to configure it manually:
1.  Edit `rpi-setup/wpa_supplicant.conf` with your actual Wi-Fi credentials.
2.  Flash the SD card.
3.  Copy `wpa_supplicant.conf` into the `boot` volume of the SD card.
4.  RPi OS moves this file to the correct location on first boot.

#### 2. Cloud-Init (Advanced)
If using an OS that supports full cloud-init (like Ubuntu Server for RPi):
1.  Edit `rpi-setup/user-data` with your Wi-Fi credentials and Password hash.
2.  Drag the `user-data` file into RPi Imager's "Customization" settings (if supported) or copy it to the `user-data` partition if using Ubuntu.

## Verification
Once booted (give it 5-10 minutes to install everything):
1.  Your Pi should be available at `http://marvin-pi.local:5000`.
2.  Open that URL on your phone or computer.
3.  If you see the Marvin Remote interface, it worked!
