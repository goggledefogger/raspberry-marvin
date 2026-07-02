#!/usr/bin/env python3
# /// script
# dependencies = [
#   "jinja2",
# ]
# ///
import http.server
import json
import urllib.parse
import os
import jinja2

from marvin_logic import (
    load_token, ensure_tmux_session, ensure_ttyd,
    save_user_data, perform_git_pull, restart_session,
    reboot_pi, shutdown_pi, inject_input, read_terminal_output,
    PORT, TTYD_PORT
)
from marvin_templates import HTML_TEMPLATE, ONBOARDING_HTML, MEMORY_HTML

AUTH_TOKEN = load_token()

# Setup Jinja2 Environment
template_env = jinja2.Environment(loader=jinja2.BaseLoader())

class InputHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        # API: Memory List
        if self.path.startswith('/api/memory/list'):
            if not self.check_auth(): return
            try:
                state_dir = os.path.expanduser("~/marvin/state")
                files = [f for f in os.listdir(state_dir) if f.endswith('.md')]
                files.sort()
                self.send_json(files)
            except:
                self.send_json([])
            return

        # API: Memory Read
        if self.path.startswith('/api/memory/read'):
            if not self.check_auth(): return
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            filename = os.path.basename(params.get('file', [''])[0])
            try:
                filepath = os.path.join(os.path.expanduser("~/marvin/state"), filename)
                with open(filepath, 'r') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-type', 'text/plain; charset=utf-8')
                self.end_headers()
                self.wfile.write(content.encode('utf-8'))
            except:
                self.send_error_response(404, "File not found")
            return

        # UI: Memory Page
        if self.path == '/memory':
            self.render_template(MEMORY_HTML, {"token_value": AUTH_TOKEN})
            return

        # UI: Onboarding Page
        if self.path == '/onboard':
            self.render_template(ONBOARDING_HTML, {"token_value": AUTH_TOKEN})
            return

        # API: Read Terminal
        if self.path.startswith('/read'):
            if not self.check_auth(): return
            output = read_terminal_output()
            self.send_response(200)
            self.send_header('Content-type', 'text/plain; charset=utf-8')
            self.end_headers()
            self.wfile.write(output)
            return

        # UI: Root (Main Chat)
        if self.path.startswith("/") and not self.path.startswith("/api"):
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            token_val = params.get('token', [""])[0]
            self.render_template(HTML_TEMPLATE, {
                "token_value": token_val,
                "ttyd_port": TTYD_PORT
            })
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            data = json.loads(self.rfile.read(content_length))
        except:
            self.send_error_response(400, "Invalid JSON")
            return

        # Guard: Auth
        client_token = data.get('token', '')
        if client_token != AUTH_TOKEN:
            self.send_error_response(403, "Invalid Token")
            return

        # Action: Save Config
        if self.path == '/save-config':
            save_user_data(data)
            self.send_json({"status": "saved"})
            return

        # Action: System Actions
        if self.path == '/system-action':
            action = data.get('action', '')
            if action == 'git-pull':
                msg = perform_git_pull()
                self.send_json({"status": "ok", "message": msg})
            elif action == 'restart-marvin':
                restart_session()
                self.send_json({"status": "ok", "message": "Restarted."})
            elif action == 'reboot':
                self.send_json({"status": "ok", "message": "Rebooting..."})
                reboot_pi()
            elif action == 'shutdown':
                self.send_json({"status": "ok", "message": "Shutting down..."})
                shutdown_pi()
            else:
                self.send_error_response(400, "Unknown Action")
            return

        # Action: Inject Input
        if self.path == '/inject':
            inject_input(text=data.get('text'), key=data.get('key'))
            self.send_json({"status": "ok"})
            return

    def check_auth(self):
        query = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query)
        token = params.get('token', [''])[0]
        if token != AUTH_TOKEN:
            self.send_response(403)
            self.end_headers()
            return False
        return True

    def render_template(self, template_str, context=None):
        if context is None: context = {}
        try:
            template = template_env.from_string(template_str)
            html = template.render(**context)
            self.send_html(html)
        except Exception as e:
            print(f"Template Error: {e}")
            self.send_error_response(500, f"Template Error: {e}")

    def send_json(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def send_html(self, html):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))

    def send_error_response(self, code, msg):
        self.send_response(code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"error": msg}).encode('utf-8'))

if __name__ == '__main__':
    # Initial startup
    perform_git_pull()
    ensure_tmux_session()
    ensure_ttyd(AUTH_TOKEN)

    print(f"Marvin Input Server live on port {PORT}")
    server = http.server.HTTPServer(('0.0.0.0', PORT), InputHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
