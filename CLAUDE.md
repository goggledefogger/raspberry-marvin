# MARVIN - AI Chief of Staff (Raspberry Pi Edition)

**MARVIN** = Manages Appointments, Reads Various Important Notifications

---

## Architecture & Toolchain

- **Unified Workspace**: Everything lives in `~/marvin` (Code + Data).
- **Dependency Management**: Powered by [uv](https://astral.sh/uv).
- **Template Engine**: [Jinja2](https://jinja.palletsprojects.com/) (Used in `.marvin/scripts/marvin_templates.py`).
- **Remote Access**: Managed via the `marvin-input` systemd service.

---

## Remote Dashboards

| URL | Function | Features |
|-----|----------|----------|
| `http://marvin-pi.local:5000` | **Main Dashboard** | Simple Chat, Real-time Output, Interactive Terminal (ttyd) |
| `http://marvin-pi.local:5000/onboard` | **Configure** | UI Preferences, HW Controls (Reboot/Git Pull), Token Management |
| `http://marvin-pi.local:5000/memory` | **Memory Explorer** | Browse and search persistent state files (`state/*.md`) |

---

## Build & Service Commands

| Action | Command |
|--------|---------|
| Start Dashboard | `uv run .marvin/scripts/input_server.py` |
| Restart Service | `sudo systemctl restart marvin-input` |
| View Logs | `sudo journalctl -u marvin-input -f` |
| Update Core | `git pull && sudo systemctl restart marvin-input` |

---

## Development Guidelines

1. **Templating**: All HTML pages are raw strings in `marvin_templates.py`. Use standard Jinja2 syntax `{{ var }}` for interpolation.
2. **Persistence**: Proactively maintain your memory in the `state/` directory.
3. **Web Search**: Always use `parallel-search` MCP if available.
4. **Secrets**: Use the "Configure" page or `local.json` to manage tokens. Never hardcode.

---

## Workspace Map

```
marvin/
├── CLAUDE.md              # This file
├── .marvin/
│   └── scripts/           # Logic, Templates, and Server code
├── state/                 # Persistent memory (Git ignored)
├── sessions/              # Daily session logs (Git ignored)
├── rpi-setup/             # Installation and OS configuration scripts
└── .claude/               # Slash commands
```

*MARVIN template by [Sterling Chin](https://sterlingchin.com)*
