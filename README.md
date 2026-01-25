# MARVIN - Your AI Chief of Staff

MARVIN is an AI assistant that remembers your conversations, tracks your goals, and helps you stay organized. It's like having a personal chief of staff who never forgets anything, running $24/7$ on your Raspberry Pi.

---

## Unified Architecture: `~/marvin`

Marvin now lives in a single, privacy-hardened workspace. Your code and your data are unified in one directory.

```bash
~/marvin/                   <- Unified Workspace
├── CLAUDE.md               # Identity and preferences
├── .claude/                # Intelligence settings (Hooks)
├── state/                  # Goals and priorities (Private - Not in Git)
├── sessions/               # Daily session logs (Private - Not in Git)
├── reports/                # Generated summaries (Private - Not in Git)
└── .marvin/                # System logic & Web interface
```

> [!IMPORTANT]
> Your personal data (`state/`, `sessions/`, etc.) is automatically ignored by Git. You can safely pull system updates without ever sharing your private info.

---

## Web Interface & Interactive Terminal

Marvin provides a versatile web dashboard for remote management:

### 1. Simple Mode (Remote Control)
- Stream live terminal output with ANSI colors.
- Use on-screen controls (Arrows, Enter, Esc, ^C) to interact with TUI prompts.
- Message Marvin directly via the text area.

### 2. Interactive Mode (ttyd)
- **High Performance**: A real interactive terminal embedded in your browser.
- **Fast**: WebSocket-based interaction with zero polling lag.
- **Security**: Access is secured with your private token via Basic Auth.
  - **User**: `marvin`
  - **Password**: `[Your Token]`

### 3. System Controls
- **Memory Explorer**: Browse and read your state files directly from the web.
- **Session Control**: Restart the Marvin session, pull updates, or reboot the device.

---

## Daily Usage

### Raspberry Pi Access
Go to: `http://marvin-pi.local:5000`

### Local Usage (Mac/Linux)
```bash
cd ~/marvin
claude
```

| Command | What It Does |
|---------|--------------|
| `/marvin` | Start your day with a briefing |
| `/end` | End session and save everything |
| `/update` | Quick checkpoint (save progress) |
| `/report` | Generate a weekly summary |
| `/help` | Show all commands and integrations |

---

## Intelligence & Memory Protocol

Marvin uses **Claude Code Hooks** to ensure he never forgets:
- **Pre-turn Reminder**: Every interaction reinforces Marvin's duty to update memory.
- **Proactive Audit**: A `Stop` hook audits every turn. If Marvin learns something new but fails to update his state files, the system blocks him from stopping and forces a memory update.

---

## Getting Updates

To pull the latest system improvements to your Pi:
```bash
ssh marvin@marvin-pi.local "cd ~/marvin && git pull && sudo systemctl restart marvin-input"
```

---

## About
Created by [Sterling Chin](https://sterlingchin.com). Because everyone deserves a chief of staff.

