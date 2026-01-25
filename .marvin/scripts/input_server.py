#!/usr/bin/env python3
import http.server
import json
import subprocess
import os
import urllib.parse

PORT = 5000
TMUX_SESSION = "marvin-session"
AUTH_TOKEN = os.environ.get("MARVIN_REMOTE_TOKEN", "default-insecure-token")

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Marvin Remote</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #1a1a1a; color: #fff; padding: 20px; display: flex; flex-direction: column; align-items: center; }
        h1 { color: #dcb158; margin-bottom: 20px; }
        form { width: 100%; max-width: 400px; }
        textarea { width: 100%; height: 100px; padding: 10px; margin-bottom: 10px; border-radius: 8px; border: 1px solid #444; background: #333; color: #fff; font-size: 16px; box-sizing: border-box; }
        button { width: 100%; padding: 15px; border-radius: 8px; border: none; background: #dcb158; color: #000; font-weight: bold; font-size: 18px; cursor: pointer; transition: background 0.2s; }
        button:active { background: #b08d46; }
        .status { margin-top: 15px; font-size: 14px; opacity: 0.8; height: 20px; text-align: center; }
        input[type="password"] { width: 100%; padding: 10px; margin-bottom: 10px; border-radius: 8px; border: 1px solid #444; background: #333; color: #fff; font-size: 16px; box-sizing: border-box; }
    </style>
</head>
<body>
    <h1>Marvin Remote</h1>
    <form id="inputForm" onsubmit="sendCheck(event)">
        <input type="password" id="token" placeholder="Access Token" value="{token_value}">
        <textarea id="cmd" placeholder="Type instructions for Marvin..." autofocus></textarea>
        <button type="submit">Send</button>
    </form>
    <div class="status" id="status"></div>
    <div style="margin-top:20px; font-size: 12px;"><a href="/onboard" style="color: #666; text-decoration: none;">Configure Marvin</a></div>

    <script>
        // Pre-fill token from URL param if present
        const urlParams = new URLSearchParams(window.location.search);
        const urlToken = urlParams.get('token');
        if (urlToken) {{
            document.getElementById('token').value = urlToken;
            // Clear from URL to look cleaner
            window.history.replaceState({}, document.title, "/");
        }} else {{
            // Try local storage
            const storedToken = localStorage.getItem('marvin_token');
            if (storedToken) document.getElementById('token').value = storedToken;
        }}

        async function sendCheck(e) {{
            e.preventDefault();
            const cmd = document.getElementById('cmd');
            const token = document.getElementById('token');
            const status = document.getElementById('status');

            if (!cmd.value.trim()) return;

            // Save token
            localStorage.setItem('marvin_token', token.value);

            status.textContent = "Sending...";

            try {{
                const res = await fetch('/inject', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ text: cmd.value, token: token.value }})
                }});

                if (res.ok) {{
                    status.textContent = "Sent!";
                    cmd.value = "";
                    setTimeout(() => status.textContent = "", 2000);
                }} else {{
                    const err = await res.json();
                    status.textContent = "Error: " + (err.error || "Unknown");
                }}
            }} catch (err) {{
                status.textContent = "Connection failed";
            }}
        }}

        // Allow Enter to submit (Shift+Enter for new line)
        document.getElementById('cmd').addEventListener('keydown', function(e) {{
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
                if text:
                    # Inject into tmux
                    # -t target-pane
                    # send-keys: text + Enter
                    subprocess.run(['tmux', 'send-keys', '-t', TMUX_SESSION, text, 'Enter'], check=True)

                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "ok", "c": text}).encode('utf-8'))
                else:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b'{"error": "No text provided"}')
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    print(f"Starting input server on port {PORT}...")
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
