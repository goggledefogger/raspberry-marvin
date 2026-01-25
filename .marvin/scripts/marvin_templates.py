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
            line-height: normal;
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

    <div id="terminal-mode" style="display: none; width: 100%; max-width: 1000px; flex: 1; border: 1px solid #333; border-radius: 8px; overflow: hidden; background: #000; position: relative;">
        <div id="terminal-auth-hint" style="position: absolute; top: 0; left: 0; right: 0; background: rgba(220, 177, 88, 0.9); color: #000; padding: 10px; font-size: 13px; text-align: center; z-index: 10; font-weight: bold;">
            🔒 Terminal Login: Use User: <code>marvin</code> and Password: <code>[Your Token]</code>
            <button onclick="this.parentElement.style.display='none'" style="margin-left: 10px; padding: 2px 8px; font-size: 11px; background: #000; color: #fff; border-radius: 4px;">Dismiss</button>
        </div>
        <iframe id="ttyd-frame" src="" style="width: 100%; height: 100%; border: none;"></iframe>
    </div>

    <div class="status" id="status"></div>
    <div class="links">
        <button id="toggle-btn" class="ctrl" onclick="toggleMode()" style="background: #333; margin-bottom: 10px;">Switch to Interactive Terminal</button><br>
        <a href="/onboard">Configure</a>
        <a href="/memory">Memory</a>
    </div>

    <script>
        const ttydUrl = "http://" + window.location.hostname + ":" + {ttyd_port};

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
            const simple = document.getElementById('simple-mode');
            if (simple.style.display === 'none') return; // Don't poll in terminal mode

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
        function toggleMode() {{
            const simple = document.getElementById('simple-mode');
            const terminal = document.getElementById('terminal-mode');
            const toggle = document.getElementById('toggle-btn');
            const frame = document.getElementById('ttyd-frame');

            if (simple.style.display === 'none') {{
                // Switch to Simple
                simple.style.display = 'flex';
                terminal.style.display = 'none';
                toggle.textContent = "Switch to Interactive Terminal";
                localStorage.setItem('marvin_view', 'simple');
                frame.src = ""; // Unload terminal
            }} else {{
                // Switch to Terminal
                simple.style.display = 'none';
                terminal.style.display = 'block';
                toggle.textContent = "Switch to Simple View";
                localStorage.setItem('marvin_view', 'terminal');
                frame.src = ttydUrl; // Load terminal on demand
            }}
        }}

        // Initial State
        const savedView = localStorage.getItem('marvin_view');
        if (savedView === 'terminal') {{
           toggleMode(); // This will set the src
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
        <div style="display: flex; gap: 5px; margin-bottom: 10px;">
            <input type="password" id="token" placeholder="Token" value="{token_value}" style="flex: 1; margin: 0;">
            <button type="button" onclick="toggleToken()" style="width: auto; margin: 0; padding: 5px 10px; font-size: 14px; background: #444; color: #fff;">Show</button>
            <button type="button" onclick="copyToken()" style="width: auto; margin: 0; padding: 5px 10px; font-size: 14px; background: #444; color: #fff;">Copy</button>
        </div>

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

        function toggleToken() {{
            const t = document.getElementById('token');
            t.type = t.type === 'password' ? 'text' : 'password';
        }}

        async function copyToken() {{
            const t = document.getElementById('token');
            try {{
                await navigator.clipboard.writeText(t.value);
                alert("Token copied to clipboard!");
            }} catch (err) {{
                t.select();
                document.execCommand('copy');
                alert("Token selected! Use Ctrl+C to copy.");
            }}
        }}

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
        const token = localStorage.getItem('marvin_token') || "";
        const fileList = document.getElementById('fileList');
        const markdown = document.getElementById('markdown');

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
            }}
        }}

        async function loadFile(filename, el) {{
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
            }}
        }}

        loadFiles();
    </script>
</body>
</html>
"""
