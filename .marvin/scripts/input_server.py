#!/usr/bin/env python3
import http.server
import json
import subprocess
import os
import urllib.parse

PORT = 5000
TMUX_SESSION = "marvin-session"

def load_token():
    # 1. Try Config File (Persistent)
    try:
        with open(os.path.expanduser("~/.marvin/state/user.json")) as f:
            cfg = json.load(f)
            if "token" in cfg and cfg["token"]:
                return cfg["token"]
    except:
        pass

    # 2. Try Environment Variable (Systemd)
    return os.environ.get("MARVIN_REMOTE_TOKEN", "default-insecure-token")

AUTH_TOKEN = load_token()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Marvin Remote</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <script src="https://cdn.jsdelivr.net/npm/ansi_up@5.1.0/ansi_up.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #121212; color: #fff; padding: 20px; display: flex; flex-direction: column; align-items: center; height: 100vh; box-sizing: border-box; }}
        h1 {{ color: #dcb158; margin-bottom: 20px; margin-top: 0; }}
        /* Terminal Window style */
        #output {{
            flex: 1; width: 100%; max-width: 800px;
            background: #1e1e1e; border: 1px solid #333; border-radius: 8px;
            padding: 15px; overflow-y: auto; overflow-x: auto;
            white-space: pre; font-family: "Menlo", "Monaco", "Courier New", monospace;
            font-size: 13px; margin-bottom: 20px; box-sizing: border-box;
            line-height: normal; # For character alignment
            color: #ccc;
        }}
        form {{ width: 100%; max-width: 800px; display: flex; gap: 10px; }}
        .controls {{ width: 100%; max-width: 800px; display: flex; gap: 5px; margin-bottom: 10px; justify-content: flex-end; }}
        textarea {{ flex: 1; height: 50px; padding: 10px; border-radius: 8px; border: 1px solid #444; background: #333; color: #fff; font-size: 16px; box-sizing: border-box; resize: none; }}
        button {{ border-radius: 8px; border: none; background: #dcb158; color: #000; font-weight: bold; font-size: 14px; cursor: pointer; transition: background 0.2s; padding: 10px 15px; }}
        button.ctrl {{ background: #444; color: #fff; }}
        button:active {{ background: #b08d46; }}
        .status {{ margin-top: 5px; font-size: 12px; opacity: 0.8; height: 20px; text-align: center; }}
        .links {{ margin-top: 10px; font-size: 12px; }}
        .links a {{ color: #666; text-decoration: none; margin: 0 10px; }}
    </style>
</head>
<body>
    <h1>Marvin Remote</h1>

    <div id="output">Loading session...</div>

    <div class="controls">
        <button class="ctrl" onclick="sendKey('Up')">&uarr;</button>
        <button class="ctrl" onclick="sendKey('Down')">&darr;</button>
        <button class="ctrl" onclick="sendKey('Escape')">Esc</button>
        <button class="ctrl" onclick="sendKey('C-c')">^C</button>
        <button class="ctrl" onclick="sendKey('Enter')" style="background: #5a5; width: auto;">Enter</button>
    </div>

    <form id="inputForm" onsubmit="sendCheck(event)">
        <input type="hidden" id="token" value="{token_value}">
        <textarea id="cmd" placeholder="Message Marvin..." autofocus></textarea>
        <button type="submit">Send</button>
    </form>
    <div class="status" id="status"></div>
    <div class="links">
        <a href="/onboard">Configure</a>
    </div>

    <script>
        // Token Logic
        const urlParams = new URLSearchParams(window.location.search);
        const urlToken = urlParams.get('token');
        if (urlToken) {{
            window.history.replaceState({{}}, document.title, "/");
            localStorage.setItem('marvin_token', urlToken);
        }}

        // Ensure input field and buttons have access to token
        // Prioritize local storage if input is empty
        const getToken = () => {{
             const inVal = document.getElementById('token').value;
             if (inVal) return inVal;
             return localStorage.getItem('marvin_token') || "";
        }};

        // Auto-Resize Textarea
        const tx = document.getElementById('cmd');
        tx.addEventListener("input", function() {{
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + "px";
            if (this.value === "") this.style.height = "50px";
        }});

        // Polling Output
        const outputDiv = document.getElementById('output');

        // Setup AnsiUp
        const ansi_up = new AnsiUp();
        ansi_up.use_classes = false;

        async function fetchOutput() {{
            try {{
                const res = await fetch('/read');
                if (res.ok) {{
                    const rawText = await res.text();

                    // Check if we are near the bottom BEFORE updating
                    // This prevents 'jump to top' glitches when innerHTML resets layout
                    const isAtBottom = (outputDiv.scrollTop + outputDiv.clientHeight >= outputDiv.scrollHeight - 50);

                    // Convert ANSI to HTML
                    const html = ansi_up.ansi_to_html(rawText);
                    outputDiv.innerHTML = html;

                    // Restore position only if we were already following the log
                    if (isAtBottom) {{
                        outputDiv.scrollTop = outputDiv.scrollHeight;
                    }}
                }}
            }} catch (e) {{
                console.error("Poll failed", e);
            }}
        }}

        // Poll every 1s
        setInterval(fetchOutput, 1000);
        fetchOutput();

        // Generic Send Function
        async function postData(payload) {{
            const status = document.getElementById('status');
            status.textContent = "Sending...";

            // Attach token
            payload.token = getToken();

            try {{
                const res = await fetch('/inject', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify(payload)
                }});

                if (res.ok) {{
                    status.textContent = "Sent!";
                    setTimeout(() => status.textContent = "", 1000);
                    setTimeout(fetchOutput, 200);
                    return true;
                }} else {{
                    const err = await res.json();
                    status.textContent = "Error: " + (err.error || "Unknown");
                    return false;
                }}
            }} catch (err) {{
                status.textContent = "Connection failed";
                return false;
            }}
        }}

        // Send Text
        async function sendCheck(e) {{
            e.preventDefault();
            const cmd = document.getElementById('cmd');
            if (!cmd.value.trim()) return;

            if (await postData({{ text: cmd.value }})) {{
                cmd.value = "";
                cmd.style.height = "50px";
            }}
        }}

        // Send Special Key
        async function sendKey(keyName) {{
            await postData({{ key: keyName }});
        }}

        // Enter to submit
        tx.addEventListener('keydown', function(e) {{
            if (e.key === 'Enter' && !e.shiftKey) {{
                e.preventDefault();
                sendCheck(e);
            }}
        }});
    </script>
</body>
</html>
"""

ONBOARDING_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Configure Marvin</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #1a1a1a; color: #fff; padding: 20px; display: flex; flex-direction: column; align-items: center; }}
        h1 {{ color: #dcb158; margin-bottom: 20px; }}
        form {{ width: 100%; max-width: 400px; }}
        label {{ display: block; margin-top: 15px; margin-bottom: 5px; color: #ccc; }}
        input[type="text"], textarea {{ width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #444; background: #333; color: #fff; font-size: 16px; box-sizing: border-box; }}
        textarea {{ height: 100px; }}
        button {{ margin-top: 25px; width: 100%; padding: 15px; border-radius: 8px; border: none; background: #dcb158; color: #000; font-weight: bold; font-size: 18px; cursor: pointer; transition: background 0.2s; }}
        button:active {{ background: #b08d46; }}
        .status {{ margin-top: 15px; font-size: 14px; height: 20px; text-align: center; color: #dcb158; }}
        input[type="password"] {{ width: 100%; padding: 10px; margin-bottom: 10px; border-radius: 8px; border: 1px solid #444; background: #333; color: #fff; font-size: 16px; box-sizing: border-box; }}
    </style>
</head>
<body>
    <h1>Configure Marvin</h1>
    <form onsubmit="saveConfig(event)">
        <label>Access Token</label>
        <input type="password" id="token" placeholder="Token" value="{token_value}">

        <label>Your Name</label>
        <input type="text" id="name" placeholder="E.g. Danny">

        <label>Role</label>
        <input type="text" id="role" placeholder="E.g. Maker">

        <label>Employer</label>
        <input type="text" id="employer" placeholder="E.g. Self">

        <label>Goals</label>
        <textarea id="goals" placeholder="- Build cool things..."></textarea>

        <button type="submit">Save Configuration</button>
    </form>
    <div class="status" id="status"></div>
    <div style="margin-top:20px; font-size: 12px;"><a href="/" style="color: #666; text-decoration: none;">Back to Remote</a></div>

    <script>
        // Load token
        const storedToken = localStorage.getItem('marvin_token');
        if (storedToken) document.getElementById('token').value = storedToken;

        async function saveConfig(e) {{
            e.preventDefault();
            const status = document.getElementById('status');
            const data = {{
                token: document.getElementById('token').value,
                name: document.getElementById('name').value,
                role: document.getElementById('role').value,
                employer: document.getElementById('employer').value,
                goals: document.getElementById('goals').value
            }};

            status.textContent = "Saving...";

            try {{
                const res = await fetch('/save-config', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify(data)
                }});

                if (res.ok) {{
                    status.textContent = "Saved! Marvin updated.";
                    localStorage.setItem('marvin_token', data.token);
                }} else {{
                    const err = await res.json();
                    status.textContent = "Error: " + (err.error || "Unknown");
                }}
            }} catch (err) {{
                status.textContent = "Connection failed";
            }}
        }}
    </script>
</body>
</html>
"""

class InputHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/onboard':
             self.send_response(200)
             self.send_header('Content-type', 'text/html')
             self.end_headers()
             # Render with empty token (js handles retrieval)
             self.wfile.write(ONBOARDING_HTML.format(token_value="").encode('utf-8'))
             return

        if self.path == '/read':
             try:
                 # Capture the last 2000 lines of the tmux session
                 # -p: print to stdout
                 # -t: target session
                 # -S: start lines history
                 output = subprocess.check_output(['tmux', 'capture-pane', '-pt', TMUX_SESSION, '-S', '-2000', '-e'], stderr=subprocess.STDOUT)
                 self.send_response(200)
                 self.send_header('Content-type', 'text/plain; charset=utf-8')
                 self.end_headers()
                 self.wfile.write(output)
             except Exception as e:
                 self.send_response(500)
                 self.send_header('Content-type', 'text/plain')
                 self.end_headers()
                 self.wfile.write(str(e).encode('utf-8'))
             return

        if self.path.startswith("/") and not self.path.startswith("/api"):
            # Serve the UI
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()

            # Helper: if token is query param, inject it (handled in JS mainly, but simple template here just in case)
            token_val = ""
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            if 'token' in params:
                token_val = params['token'][0]

            self.wfile.write(HTML_TEMPLATE.format(token_value=token_val).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == '/save-config':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data)

                # Check Auth
                client_token = data.get('token', '')
                if client_token != AUTH_TOKEN:
                    self.send_response(403)
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Invalid Token"}).encode('utf-8'))
                    return

                # Save config logic
                # Path relative to script: ../../state
                # But safer to assume we are running from inside .marvin/
                # Let's find relative path
                script_dir = os.path.dirname(os.path.abspath(__file__))
                state_dir = os.path.abspath(os.path.join(script_dir, "../../state"))

                if not os.path.exists(state_dir):
                     os.makedirs(state_dir, exist_ok=True)

                # Save user.json
                with open(os.path.join(state_dir, "user.json"), "w") as f:
                    json.dump(data, f, indent=2)

                # Update goals.md if goals provided
                if 'goals' in data:
                     with open(os.path.join(state_dir, "goals.md"), "w") as f:
                          f.write(f"# Goals\n\nUpdated via Web UI\n\n## Current Goals\n\n{data['goals']}\n")

                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "saved"}).encode('utf-8'))

            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
            return

        if self.path == '/inject':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data)

                # Check Auth
                client_token = data.get('token', '')
                if client_token != AUTH_TOKEN:
                    self.send_response(403)
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Invalid Token"}).encode('utf-8'))
                    return

                text = data.get('text', '')
                key = data.get('key', '')

                if key:
                     # Send special key directly
                    subprocess.run(['tmux', 'send-keys', '-t', TMUX_SESSION, key], check=True)
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "ok", "k": key}).encode('utf-8'))

                elif text:
                    # Inject text + Enter
                    subprocess.run(['tmux', 'send-keys', '-t', TMUX_SESSION, text, 'Enter'], check=True)
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "ok", "c": text}).encode('utf-8'))
                else:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b'{"error": "No text or key provided"}')
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
            return
        else:
            self.send_response(404)
            self.end_headers()

def ensure_tmux_session():
    """Ensure the tmux session exists and Marvin is running."""
    try:
        # Check if session exists
        subprocess.check_call(['tmux', 'has-session', '-t', TMUX_SESSION], stderr=subprocess.DEVNULL)
        print(f"Attached to existing session: {TMUX_SESSION}")
    except subprocess.CalledProcessError:
        # Session does not exist, create it
        print(f"Creating new session: {TMUX_SESSION}")
        subprocess.check_call(['tmux', 'new-session', '-d', '-s', TMUX_SESSION])

        # Start Marvin (Claude) with personality injection
        # We assume default workspace ~/marvin for headless reliability
        # 'claude' should be in path if installed via npm -g
        # We launch with an initial prompt so Marvin activates immediately

        # Determine user name (fallback to 'Maker')
        user_name = "Maker"
        try:
            with open(os.path.expanduser("~/.marvin/state/user.json")) as f:
                user_name = json.load(f).get("name", "Maker")
        except:
            pass

        prompt = f"Hello! You are Marvin, an AI assistant on a Raspberry Pi. Check the current directory for context. Act alive and ready to help. Greet {user_name}."

        # Escape quotes for shell safety if needed, though simple strings are usually fine
        # We use a slight delay to ensure session is ready
        # cd ~/marvin && claude "PROMPT"
        init_cmd = f'cd ~/marvin && claude "{prompt}"'

        subprocess.check_call(['tmux', 'send-keys', '-t', TMUX_SESSION, init_cmd, 'Enter'])
        print("Started Marvin in tmux session.")

if __name__ == '__main__':
    print(f"Starting input server on port {PORT}...")

    # Auto-Update (Self-Healing)
    # Try to pull latest code from git before doing anything
    try:
        print("Checking for updates...")
        script_dir = os.path.dirname(os.path.abspath(__file__))
        repo_dir = os.path.abspath(os.path.join(script_dir, "../../"))
        subprocess.call(['git', '-C', repo_dir, 'pull'], timeout=10)
    except Exception as e:
        print(f"Auto-update failed: {e}")

    # Ensure workspace exists (Self-Healing)
    workspace_dir = os.path.expanduser("~/marvin")
    if not os.path.exists(workspace_dir):
        print(f"Creating missing workspace: {workspace_dir}")
        os.makedirs(workspace_dir, exist_ok=True)

    # Ensure Marvin is running
    ensure_tmux_session()

    if AUTH_TOKEN == "default-insecure-token":
        print("WARNING: Using insecure default token. Set MARVIN_REMOTE_TOKEN env var.")
    else:
        print(f"Secured with token: {AUTH_TOKEN[:4]}...{AUTH_TOKEN[-4:]}")

    server = http.server.HTTPServer(('0.0.0.0', PORT), InputHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    print("Server stopped.")
