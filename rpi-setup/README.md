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
    - **Choose OS**: Select **Raspberry Pi OS (64-bit)**.
    - **Choose Storage**: Select your SD Card.
    - Click **NEXT**.
    - **Click EDIT SETTINGS** (The "Customisation" popup).
      - **General**: Set Hostname (`marvin-pi`), User (`marvin`), Password, and Wi-Fi.
      - **Services**: Enable SSH.
    - Click **YES** to apply settings and write the image.
      *(This is Critical for Bookworm Wi-Fi support)*.

2.  **Run the Deploy Script**:
    - Unplug and Re-plug your SD card so it mounts on your Mac.
    - Run this command (it copies the Marvin installer to the card):
      ```bash
      ./rpi-setup/deploy_to_sd.sh
      ```
    - The script will copy the `auto-install.sh` to the correct place.

3.  **Boot & Install**:
    - Put the SD card in your Pi and power it on.
    - Wait 2-3 minutes for it to boot and connect to Wi-Fi.
    - SSH into the Pi:
      ```bash
      ssh marvin@marvin-pi.local
      ```
    - Run the installer (it's already on the card):
      ```bash
      bash /boot/auto-install.sh
      ```

### Troubleshooting
If `marvin-pi.local` is not found:
- Check your Wi-Fi credentials.
- Try `ssh marvin@raspberrypi.local` (default hostname fallback).
- Connect a monitor and keyboard to debug or run the installer manually.
