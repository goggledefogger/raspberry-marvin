#!/usr/bin/env python3
import http.server
import json
import subprocess
import os
import urllib.parse
import shlex

PORT = 5000
TMUX_SESSION = "marvin-session"
TTYD_PORT = 5001
TTYD_URL = "https://github.com/tsl0922/ttyd/releases/download/1.7.7/ttyd.aarch64"
TTYD_PATH = os.path.expanduser("~/.local/bin/ttyd")

def load_token():
    # 1. Try Config File (Persistent)
    try:
        with open(os.path.expanduser("~/marvin/state/user.json")) as f:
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

    <div id="simple-mode" style="display: flex; flex-direction: column; align-items: center; width: 100%; flex: 1;">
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
    </div>

    <div id="terminal-mode" style="display: none; width: 100%; max-width: 1000px; flex: 1; border: 1px solid #333; border-radius: 8px; overflow: hidden; background: #000;">
        <iframe id="ttyd-frame" src="" style="width: 100%; height: 100%; border: none;"></iframe>
    </div>

    <div class="status" id="status"></div>
    <div class="links">
        <button id="toggle-btn" class="ctrl" onclick="toggleMode()" style="background: #333; margin-bottom: 10px;">Switch to Interactive Terminal</button><br>
        <a href="/onboard">Configure</a>
        <a href="/memory">Memory</a>
    </div>

    <script>
        // Adjust iframe SRC based on current hostname
        const frame = document.getElementById('ttyd-frame');
        if (frame) frame.src = "http://" + window.location.hostname + ":" + {ttyd_port};

        // Token Logic
        const urlParams = new URLSearchParams(window.location.search);
        const urlToken = urlParams.get('token');
        if (urlToken) {{
            window.history.replaceState({{}}, document.title, "/");
            localStorage.setItem('marvin_token', urlToken);
        }}

        // Ensure input field and buttons have access to token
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
        const ansi_up = new AnsiUp();
        ansi_up.use_classes = false;

        async function fetchOutput() {{
            try {{
                const res = await fetch('/read');
                if (res.ok) {{
                    const rawText = await res.text();
                    const isAtBottom = (outputDiv.scrollTop + outputDiv.clientHeight >= outputDiv.scrollHeight - 50);
                    const html = ansi_up.ansi_to_html(rawText);
                    outputDiv.innerHTML = html;
                    if (isAtBottom) outputDiv.scrollTop = outputDiv.scrollHeight;
                }}
            }} catch (e) {{}}
        }}

        // Mode Switching
        async function toggleMode() {{
            const simple = document.getElementById('simple-mode');
            const terminal = document.getElementById('terminal-mode');
            const toggle = document.getElementById('toggle-btn');

            if (simple.style.display === 'none') {{
                simple.style.display = 'flex';
                terminal.style.display = 'none';
                toggle.textContent = "Switch to Interactive Terminal";
                localStorage.setItem('marvin_view', 'simple');
            }} else {{
                simple.style.display = 'none';
                terminal.style.display = 'block';
                toggle.textContent = "Switch to Simple View";
                localStorage.setItem('marvin_view', 'terminal');
                const fr = document.getElementById('ttyd-frame');
                fr.src = fr.src; // Reload
            }}
        }}

        // Initial State
        const savedView = localStorage.getItem('marvin_view');
        if (savedView === 'terminal') {{
           document.getElementById('simple-mode').style.display = 'none';
           document.getElementById('terminal-mode').style.display = 'block';
           document.getElementById('toggle-btn').textContent = "Switch to Simple View";
        }}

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

        <label>Startup Model</label>
        <select id="model" style="width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #444; background: #333; color: #fff; font-size: 16px;">
            <option value="haiku">Haiku (Faster/Cheaper)</option>
            <option value="sonnet">Sonnet (Standard)</option>
            <option value="opus">Opus (Powerful)</option>
        </select>

        <label>Permissions (Auto-Approve)</label>
        <select id="permissions" style="width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #444; background: #333; color: #fff; font-size: 16px;">
            <option value="default">Ask for everything (Safer)</option>
            <option value="auto">Auto-Approve All (Risky)</option>
        </select>

        <button type="submit">Save Configuration</button>
    </form>
    <div class="status" id="status"></div>

    <hr style="width:100%; max-width:400px; border: 0; border-top: 1px solid #444; margin: 30px 0;">

    <h2 style="color: #ccc; font-size: 1.2em;">System Controls</h2>
    <div style="width: 100%; max-width: 400px; display: flex; flex-direction: column; gap: 10px;">
        <button onclick="sendSystemAction('restart-marvin')" style="background: #dcb158; color: #000;">Restart Marvin Session</button>
        <button onclick="sendSystemAction('git-pull')" style="background: #444; color: #fff;">Pull Latest Updates</button>
        <div style="display: flex; gap: 10px;">
            <button onclick="confirmAction('reboot')" style="background: #a33; color: #fff;">Reboot Pi</button>
            <button onclick="confirmAction('shutdown')" style="background: #800; color: #fff;">Shutdown Pi</button>
        </div>
    </div>

    <div style="margin-top:20px; font-size: 12px;"><a href="/" style="color: #666; text-decoration: none;">Back to Remote</a></div>

    <script>
        const storedToken = localStorage.getItem('marvin_token');
        if (storedToken) document.getElementById('token').value = storedToken;

        // Fetch current config to populate fields
        // (For now we rely on defaults or what was typed, strict two-way binding would need an endpoint to GET config)
        // Ideally we would fetch /api/config here. Let's add that TODO for later or just accept overwrite for MVP.

        async function saveConfig(e) {{
            e.preventDefault();
            const status = document.getElementById('status');
            const data = {{
                token: document.getElementById('token').value,
                name: document.getElementById('name').value,
                role: document.getElementById('role').value,
                employer: document.getElementById('employer').value,
                goals: document.getElementById('goals').value,
                model: document.getElementById('model').value,
                permissions: document.getElementById('permissions').value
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

        async function confirmAction(action) {{
            if (confirm("Are you sure you want to " + action + "?")) {{
                await sendSystemAction(action);
            }}
        }}

        async function sendSystemAction(action) {{
            const status = document.getElementById('status');
            const token = document.getElementById('token').value || localStorage.getItem('marvin_token');

            status.textContent = "Processing " + action + "...";

            try {{
                const res = await fetch('/system-action', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ token: token, action: action }})
                }});

                const data = await res.json();
                if (res.ok) {{
                    status.textContent = "Success: " + (data.message || "Done");
                }} else {{
                    status.textContent = "Error: " + (data.error || "Unknown");
                }}
            }} catch (err) {{
                status.textContent = "Connection failed";
            }}
        }}
    </script>
</body>
</html>
"""

MEMORY_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Marvin Memory</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #121212; color: #ccc; margin: 0; display: flex; height: 100vh; overflow: hidden; }}
        #sidebar {{ width: 250px; background: #1a1a1a; border-right: 1px solid #333; padding: 20px; box-sizing: border-box; display: flex; flex-direction: column; }}
        #content {{ flex: 1; padding: 40px; overflow-y: auto; background: #121212; color: #ccc; }}
        h1 {{ color: #dcb158; margin-top: 0; margin-bottom: 20px; font-size: 1.2em; }}
        ul {{ list-style: none; padding: 0; }}
        li {{ padding: 10px; cursor: pointer; border-radius: 4px; color: #888; transition: 0.2s; margin-bottom: 2px; }}
        li:hover {{ background: #333; color: #fff; }}
        li.active {{ background: #dcb158; color: #000; font-weight: bold; }}
        a.back {{ color: #666; text-decoration: none; margin-top: auto; font-size: 0.9em; }}
        /* Markdown Styles */
        #markdown {{ max-width: 800px; margin: 0 auto; }}
        #markdown h1, #markdown h2, #markdown h3 {{ color: #dcb158; }}
        #markdown code {{ background: #333; padding: 2px 4px; border-radius: 3px; font-family: monospace; }}
        #markdown pre {{ background: #222; padding: 15px; border-radius: 5px; overflow-x: auto; }}
        #markdown p {{ line-height: 1.6; }}
        #markdown a {{ color: #dcb158; }}
    </style>
</head>
<body>
    <div id="sidebar">
        <h1>Memory Access</h1>
        <ul id="fileList">Loading...</ul>
        <a href="/" class="back">&larr; Back to Marvin</a>
    </div>
    <div id="content">
        <div id="markdown">Select a memory file to view...</div>
    </div>

    <script>
        // Token Logic
        const token = localStorage.getItem('marvin_token') || "";

        // Elements
        const fileList = document.getElementById('fileList');
        const markdown = document.getElementById('markdown');

        // Fetch List
        async function loadFiles() {{
            try {{
                const res = await fetch('/api/memory/list?token=' + token);
                const files = await res.json();
                fileList.innerHTML = "";
                files.forEach(f => {{
                    const li = document.createElement('li');
                    li.textContent = f;
                    li.onclick = () => loadFile(f, li);
                    fileList.appendChild(li);
                }});
            }} catch (e) {{
                fileList.innerHTML = "Error loading list. Check console.";
                console.error(e);
            }}
        }}

        // Load File
        async function loadFile(filename, el) {{
            // highlight
            document.querySelectorAll('li').forEach(l => l.classList.remove('active'));
            el.classList.add('active');

            markdown.innerHTML = "Loading...";

            try {{
                const res = await fetch('/api/memory/read?file=' + filename + '&token=' + token);
                if (!res.ok) throw new Error("Failed to load");
                const text = await res.text();
                markdown.innerHTML = marked.parse(text);
            }} catch (e) {{
                markdown.innerHTML = "Error loading file content.";
                console.error(e);
            }}
        }}

        // Init
        loadFiles();
    </script>
</body>
</html>
"""

class InputHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        # API Endpoints for Memory
        if self.path.startswith('/api/memory/list'):
             # Verify Token
             token_val = ""
             query = urllib.parse.urlparse(self.path).query
             params = urllib.parse.parse_qs(query)
             if 'token' in params:
                 token_val = params['token'][0]

             if token_val != AUTH_TOKEN:
                 self.send_response(403)
                 self.end_headers()
                 self.wfile.write(b'[]')
                 return

             # List files in state dir
             try:
                 state_dir = os.path.expanduser("~/marvin/state")
                 if not os.path.exists(state_dir):
                     os.makedirs(state_dir, exist_ok=True)

                 files = [f for f in os.listdir(state_dir) if f.endswith('.md')]
                 files.sort()

                 self.send_response(200)
                 self.send_header('Content-type', 'application/json')
                 self.end_headers()
                 self.wfile.write(json.dumps(files).encode('utf-8'))
             except Exception as e:
                 self.send_response(500)
                 self.end_headers()
                 self.wfile.write(b'[]')
             return

        if self.path.startswith('/api/memory/read'):
             # Verify Token
             token_val = ""
             query = urllib.parse.urlparse(self.path).query
             params = urllib.parse.parse_qs(query)
             if 'token' in params:
                 token_val = params['token'][0]

             if token_val != AUTH_TOKEN:
                 self.send_response(403)
                 self.end_headers()
                 self.wfile.write(b'Access Denied')
                 return

             filename = ""
             if 'file' in params:
                 filename = params['file'][0]

             # Security: Basename only
             filename = os.path.basename(filename)

             try:
                 state_dir = os.path.expanduser("~/marvin/state")
                 filepath = os.path.join(state_dir, filename)

                 if os.path.exists(filepath):
                     with open(filepath, 'r') as f:
                         content = f.read()
                     self.send_response(200)
                     self.send_header('Content-type', 'text/plain; charset=utf-8')
                     self.end_headers()
                     self.wfile.write(content.encode('utf-8'))
                 else:
                     self.send_response(404)
                     self.end_headers()
                     self.wfile.write(b'File not found')
             except Exception as e:
                 self.send_response(500)
                 self.end_headers()
                 self.wfile.write(str(e).encode('utf-8'))
             return

        if self.path == '/memory':
             self.send_response(200)
             self.send_header('Content-type', 'text/html')
             self.end_headers()
             # Render with empty token (js handles retrieval)
             self.wfile.write(MEMORY_HTML.format().encode('utf-8'))
             return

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

            self.wfile.write(HTML_TEMPLATE.format(
                token_value=token_val,
                ttyd_port=TTYD_PORT
            ).encode('utf-8'))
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
                # Always use persistent workspace
                state_dir = os.path.expanduser("~/marvin/state")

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

        if self.path == '/system-action':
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

                action = data.get('action', '')

                if action == 'git-pull':
                    # Pull in the repo dir
                    script_dir = os.path.dirname(os.path.abspath(__file__))
                    repo_dir = os.path.abspath(os.path.join(script_dir, "../../"))
                    res = subprocess.run(['git', '-C', repo_dir, 'pull'], capture_output=True, text=True)
                    output = res.stdout + "\n" + res.stderr
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "ok", "message": output}).encode('utf-8'))
                    return

                elif action == 'restart-marvin':
                    # Kill existing session
                    try:
                        subprocess.run(['tmux', 'kill-session', '-t', TMUX_SESSION], check=False)
                    except:
                        pass

                    # Start new one
                    ensure_tmux_session()

                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "ok", "message": "Marvin session restarted."}).encode('utf-8'))
                    return

                elif action == 'reboot':
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "ok", "message": "Rebooting..."}).encode('utf-8'))
                    subprocess.Popen(['sudo', 'reboot'])
                    return

                elif action == 'shutdown':
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "ok", "message": "Shutting down..."}).encode('utf-8'))
                    subprocess.Popen(['sudo', 'shutdown', '-h', 'now'])
                    return

                else:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Unknown Action"}).encode('utf-8'))
                    return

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
                    # -l: literal string (prevents parsing text as tmux keys)
                    # --: stop option parsing (prevents leading hyphens from being flags)
                    subprocess.run(['tmux', 'send-keys', '-t', TMUX_SESSION, '-l', '--', text], check=True)
                    subprocess.run(['tmux', 'send-keys', '-t', TMUX_SESSION, 'Enter'], check=True)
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
        model_flag = "--model haiku" # Default per user request
        perm_flag = ""

        try:
            with open(os.path.expanduser("~/marvin/state/user.json")) as f:
                cfg = json.load(f)
                user_name = cfg.get("name", "Maker")

                # Model selection
                m = cfg.get("model", "haiku")
                if m == "opus": model_flag = "--model opus"
                elif m == "sonnet": model_flag = "--model sonnet"
                else: model_flag = "--model haiku"

                # Permissions
                p = cfg.get("permissions", "default")
                if p == "auto":
                    perm_flag = "--dangerously-skip-permissions"
        except:
            pass

        prompt = f"Hello! You are Marvin, an AI assistant on a Raspberry Pi. Check the current directory for context. Act alive and ready to help. Greet {user_name}."

        # Inject persistent persona via system prompt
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

        # Use shlex.quote for safe shell command construction
        quoted_prompt = shlex.quote(prompt)
        quoted_sys_prompt = shlex.quote(system_prompt)

        # Build the command with flags
        claude_cmd = f"claude {model_flag} {perm_flag} --append-system-prompt {quoted_sys_prompt} {quoted_prompt}"
        init_cmd = f"cd ~/marvin && {claude_cmd}"

        # -l: literal string (prevents parsing text as tmux keys)
        # --: stop option parsing (prevents leading hyphens from being flags)
        subprocess.check_call(['tmux', 'send-keys', '-t', TMUX_SESSION, '-l', '--', init_cmd])
        subprocess.check_call(['tmux', 'send-keys', '-t', TMUX_SESSION, 'Enter'])
        print("Started Marvin in tmux session.")

def ensure_ttyd():
    """Ensure ttyd is installed and running."""
    # 1. Download if missing
    if not os.path.exists(TTYD_PATH):
        print(f"Downloading ttyd from {TTYD_URL}...")
        os.makedirs(os.path.dirname(TTYD_PATH), exist_ok=True)
        try:
            subprocess.check_call(['curl', '-L', '-o', TTYD_PATH, TTYD_URL])
            os.chmod(TTYD_PATH, 0o755)
        except Exception as e:
            print(f"Failed to download ttyd: {e}")
            return

    # 2. Check if running
    try:
        # Simple check for process on TTYD_PORT
        output = subprocess.getoutput(f"ss -tulpn | grep :{TTYD_PORT}")
        if f":{TTYD_PORT}" in output:
            print(f"ttyd already running on port {TTYD_PORT}")
            return
    except:
        pass

    # 3. Start it
    print(f"Starting ttyd on port {TTYD_PORT}...")
    # Auth format: -c user:pass
    auth = f"marvin:{AUTH_TOKEN}"
    cmd = [
        TTYD_PATH,
        "-p", str(TTYD_PORT),
        "-c", auth,
        "-t", "disableLeaveAlert=true",
        "-t", "fontSize=14",
        "-t", "theme={'background': '#000000'}",
        "tmux", "attach", "-t", TMUX_SESSION
    ]
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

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

    # Ensure Interactive Terminal (ttyd) is running
    ensure_ttyd()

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
