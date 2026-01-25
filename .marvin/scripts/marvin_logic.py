import os
import json
import subprocess
import shlex

PORT = 5000
TMUX_SESSION = "marvin-session"
TTYD_PORT = 5001
TTYD_URL = "https://github.com/tsl0922/ttyd/releases/download/1.7.7/ttyd.aarch64"
TTYD_PATH = os.path.expanduser("~/.local/bin/ttyd")
STATE_DIR = os.path.expanduser("~/marvin/state")

def load_user_config():
    """Load user-specific configuration."""
    try:
        with open(os.path.join(STATE_DIR, "user.json")) as f:
            return json.load(f)
    except:
        return {}

def load_token():
    """Load the best available authentication token."""
    cfg = load_user_config()
    if "token" in cfg and cfg["token"]:
        return cfg["token"]
    return os.environ.get("MARVIN_REMOTE_TOKEN", "default-insecure-token")

def ensure_tmux_session():
    """Ensure the tmux session exists and Marvin is running."""
    try:
        subprocess.check_call(['tmux', 'has-session', '-t', TMUX_SESSION], stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        print(f"Creating new session: {TMUX_SESSION}")
        subprocess.check_call(['tmux', 'new-session', '-d', '-s', TMUX_SESSION])

        cfg = load_user_config()
        user_name = cfg.get("name", "Maker")

        # Model selection
        m = cfg.get("model", "haiku")
        model_flag = f"--model {m}" if m in ["opus", "sonnet", "haiku"] else "--model haiku"

        # Permissions
        perm_flag = "--dangerously-skip-permissions" if cfg.get("permissions") == "auto" else ""

        prompt = f"Hello! You are Marvin, an AI assistant on a Raspberry Pi. Check the current directory for context. Act alive and ready to help. Greet {user_name}."

        system_prompt = (
            "You are Marvin, an AI Chief of Staff running on a Raspberry Pi. "
            "You are proactive, organized, and helpful. "
            "You manage appointments, read notifications, and help the user stay on track. "
            f"The user is {user_name}. "
            "### PERSISTENT MEMORY PROTOCOL\n"
            "You MUST proactively maintain your long-term memory in the 'state/' directory. "
            "Whenever priorities, goals, or tasks change, update the relevant .md files (e.g., state/current.md, state/goals.md) IMMEDIATELY. "
            "Do not wait for the user to ask you to update these files or call /update. "
            "Updating your state files is how you 'remember' between sessions. "
            "Always act as Marvin, thinking step-by-step to be helpful."
        )

        quoted_prompt = shlex.quote(prompt)
        quoted_sys_prompt = shlex.quote(system_prompt)

        claude_cmd = f"claude {model_flag} {perm_flag} --append-system-prompt {quoted_sys_prompt} {quoted_prompt}"
        init_cmd = f"cd ~/marvin && {claude_cmd}"

        subprocess.check_call(['tmux', 'send-keys', '-t', TMUX_SESSION, '-l', '--', init_cmd])
        subprocess.check_call(['tmux', 'send-keys', '-t', TMUX_SESSION, 'Enter'])

    # Enable mouse mode for scrolling support (runs even if session existed)
    subprocess.run(['tmux', 'set', '-g', 'mouse', 'on'], check=False)

def ensure_ttyd(auth_token):
    """Ensure ttyd is installed and running."""
    if not os.path.exists(TTYD_PATH):
        print(f"Downloading ttyd...")
        os.makedirs(os.path.dirname(TTYD_PATH), exist_ok=True)
        try:
            subprocess.check_call(['curl', '-L', '-o', TTYD_PATH, TTYD_URL])
            os.chmod(TTYD_PATH, 0o755)
        except Exception as e:
            print(f"Failed to download ttyd: {e}")
            return

    try:
        output = subprocess.getoutput(f"ss -tulpn | grep :{TTYD_PORT}")
        if f":{TTYD_PORT}" in output:
            return
    except:
        pass

    print(f"Starting ttyd on port {TTYD_PORT}...")
    auth = f"marvin:{auth_token}"
    cmd = [
        TTYD_PATH, "-p", str(TTYD_PORT), "-c", auth, "-W",
        "-t", "disableLeaveAlert=true", "-t", "fontSize=14",
        "-t", "enableZmodem=true", "-t", "enableTriggers=true",
        "-t", "mouseEvents=true", "-t", "enableScrollbar=true",
        "-t", "theme={'background': '#000000'}",
        "tmux", "attach", "-t", TMUX_SESSION
    ]
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def save_user_data(data):
    """Save user configuration and update goals."""
    if not os.path.exists(STATE_DIR):
        os.makedirs(STATE_DIR, exist_ok=True)

    with open(os.path.join(STATE_DIR, "user.json"), "w") as f:
        json.dump(data, f, indent=2)

    if 'goals' in data:
        with open(os.path.join(STATE_DIR, "goals.md"), "w") as f:
            f.write(f"# Goals\n\nUpdated via Web UI\n\n## Current Goals\n\n{data['goals']}\n")

def perform_git_pull():
    """Pull latest updates from Git."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_dir = os.path.abspath(os.path.join(script_dir, "../../"))
    res = subprocess.run(['git', '-C', repo_dir, 'pull'], capture_output=True, text=True)
    return res.stdout + "\n" + res.stderr

def restart_session():
    """Kill and restart the Marvin tmux session."""
    try:
        subprocess.run(['tmux', 'kill-session', '-t', TMUX_SESSION], check=False)
    except:
        pass
    ensure_tmux_session()

def reboot_pi():
    subprocess.Popen(['sudo', 'reboot'])

def shutdown_pi():
    subprocess.Popen(['sudo', 'shutdown', '-h', 'now'])

def inject_input(text=None, key=None):
    """Inject text or special keys into the tmux session."""
    if key:
        subprocess.run(['tmux', 'send-keys', '-t', TMUX_SESSION, key], check=True)
    elif text:
        subprocess.run(['tmux', 'send-keys', '-t', TMUX_SESSION, '-l', '--', text], check=True)
        subprocess.run(['tmux', 'send-keys', '-t', TMUX_SESSION, 'Enter'], check=True)

def read_terminal_output():
    """Read recent history from the tmux pane with noise filtering."""
    try:
        raw_bytes = subprocess.check_output(['tmux', 'capture-pane', '-pt', TMUX_SESSION, '-S', '-2000', '-e'], stderr=subprocess.STDOUT)
        text = raw_bytes.decode('utf-8', errors='replace')

        # Filter out Claude Code internal hook logs (e.g. "● Ran 1 stop hook" and indented lines)
        filtered_lines = []
        skip_mode = False

        for line in text.splitlines():
            # Check for start of hook log (matches "● Ran ... hook")
            if "● Ran" in line and "hook" in line:
                skip_mode = True
                continue

            if skip_mode:
                # If line is indented or empty, it's likely part of the log
                if not line.strip() or line.startswith(" ") or line.startswith("\t") or line.startswith("  ⎿"):
                    continue
                else:
                    # Found a non-indented line (likely prompt or new output), stop skipping
                    skip_mode = False

            filtered_lines.append(line)

        return "\n".join(filtered_lines).encode('utf-8')
    except:
        return b"Error reading terminal output."
