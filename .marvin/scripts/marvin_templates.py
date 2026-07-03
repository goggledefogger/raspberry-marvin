HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Marvin Remote</title>
    <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=0">
    <script src="https://cdn.jsdelivr.net/npm/ansi_up@5.1.0/ansi_up.min.js"></script>
    <style>
        :root { --primary: #dcb158; --bg: #121212; --surface: #1e1e1e; --text: #fff; --text-dim: #ccc; }

        /* App Shell Layout */
        *, *::before, *::after { box-sizing: border-box; }
        html, body { height: 100%; width: 100%; margin: 0; padding: 0; overflow: hidden; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            background: var(--bg); color: var(--text);
            display: flex; flex-direction: column; align-items: center;
        }

        header { width: 100%; text-align: center; padding: 15px 0 5px 0; flex-shrink: 0; }
        h1 { color: var(--primary); margin: 0; font-size: 1.4rem; }

        main {
            flex: 1; width: 100%; max-width: 1000px; display: flex; flex-direction: column;
            min-height: 0; padding: 0 10px; overflow: hidden;
        }

        footer {
            width: 100%; max-width: 800px; flex-shrink: 0; padding: 5px 10px 15px 10px;
            display: flex; flex-direction: column; align-items: center;
        }

        /* View Containers */
        #simple-mode, #terminal-mode { display: flex; flex-direction: column; flex: 1; min-height: 0; width: 100%; }

        #output {
            flex: 1; width: 100%; background: var(--surface); border: 1px solid #333; border-radius: 12px;
            padding: 12px; overflow-y: auto; overflow-x: hidden;
            white-space: pre-wrap; word-wrap: break-word; word-break: break-all;
            font-family: "Menlo", "Monaco", "Courier New", monospace;
            font-size: 13px; line-height: 1.4; color: var(--text-dim);
        }

        #terminal-mode { border: 1px solid #333; border-radius: 12px; overflow: hidden; background: #000; position: relative; flex: 1; display: flex; flex-direction: column; touch-action: contain; }
        #ttyd-frame { width: 100%; flex: 1; border: none; overflow: auto; -webkit-overflow-scrolling: touch; pointer-events: auto; }

        #terminal-auth-hint {
            position: absolute; top: 0; left: 0; right: 0;
            background: rgba(220, 177, 88, 0.95); color: #000;
            padding: 8px; font-size: 11px; text-align: center;
            z-index: 10; font-weight: bold; backdrop-filter: blur(4px);
        }

        /* Form & Controls */
        .controls { width: 100%; display: flex; gap: 8px; margin-bottom: 10px; margin-top: 5px; }
        .controls button { flex: 1; height: 44px; padding: 0; }

        form { width: 100%; display: flex; gap: 10px; align-items: flex-end; }
        textarea {
            flex: 1; min-height: 44px; max-height: 100px; padding: 12px;
            border-radius: 12px; border: 1px solid #444; background: #333;
            color: #fff; font-size: 16px; box-sizing: border-box; resize: none;
            line-height: 1.4;
        }

        button {
            border-radius: 12px; border: none; background: var(--primary);
            color: #000; font-weight: bold; font-size: 14px; cursor: pointer;
            transition: opacity 0.2s, transform 0.1s; padding: 10px 20px;
            display: flex; align-items: center; justify-content: center;
        }
        button.ctrl { background: #444; color: #fff; }
        button:active { transform: scale(0.98); opacity: 0.8; }

        .status { font-size: 12px; opacity: 0.8; height: 18px; margin: 2px 0; text-align: center; }
        .links { width: 100%; display: flex; flex-direction: column; align-items: center; gap: 10px; }
        .links-row { display: flex; gap: 20px; }
        .links a { color: #888; text-decoration: none; font-size: 14px; }

        #toggle-btn { width: 100%; max-width: 300px; background: #333; color: #fff; height: 40px; }
        .links.minimal .links-row { display: none; }
        .links.minimal { gap: 0; }

        @media (max-width: 600px) {
            header { padding: 10px 0 0 0; }
            h1 { font-size: 1.2rem; }
            main { padding: 5px 10px; }
            footer { padding: 5px 10px 15px 10px; }
            .controls button { height: 50px; font-size: 1.2rem; }
            #output { font-size: 12px; }
        }

        @media (min-width: 601px) {
            #terminal-controls, #keys-toggle-btn { display: none !important; }
        }
    </style>
</head>
<body>
    <header><h1>Marvin Remote</h1></header>

    <main>
        <div id="simple-mode">
            <div id="output">Loading session...</div>
        </div>

        <div id="terminal-mode" style="display:none">
            <div id="terminal-auth-hint">
                🔒 Login: <code>marvin</code> / <code>[Your Token]</code>
                <button onclick="this.parentElement.style.display='none'" style="display:inline; margin-left: 8px; padding: 2px 6px; font-size: 10px; background: #000; color: #fff; border-radius: 4px;">Hide</button>
            </div>
            <iframe id="ttyd-frame" src="" style="width: 100%; height: 100%; border: none;"></iframe>
        </div>
    </main>

    <footer id="footer">
    <footer id="footer">
        <div id="simple-controls" class="controls">
            <button class="ctrl" onclick="sendKey('Up')">&uarr;</button>
            <button class="ctrl" onclick="sendKey('Down')">&darr;</button>
            <button class="ctrl" onclick="sendKey('Escape')">Esc</button>
            <button class="ctrl" onclick="sendKey('C-c')">^C</button>
            <button class="ctrl" onclick="sendKey('Enter')" style="background: #28a745; color: #fff; flex: 2;">Enter</button>
        </div>

        <button id="keys-toggle-btn" class="ctrl" onclick="toggleKeys()" style="display:none; width: 100%; margin-bottom: 10px; background: #333; color: #aaa; font-size: 12px; height: 32px;">Show Keyboard Controls ⌨️</button>

        <div id="terminal-controls" style="display:none; flex-direction: column; gap: 5px; width: 100%; margin-bottom: 10px;">
            <div class="controls" style="margin: 0;">
                <button class="ctrl" onclick="sendKey('Tab')">Tab</button>
                <button class="ctrl" onclick="sendKey('Up')">&uarr;</button>
                <button class="ctrl" onclick="sendKey('Escape')">Esc</button>
                <button class="ctrl" onclick="sendKey('C-c')">^C</button>
            </div>
            <div class="controls" style="margin: 0;">
                <button class="ctrl" onclick="sendKey('Left')">&larr;</button>
                <button class="ctrl" onclick="sendKey('Down')">&darr;</button>
                <button class="ctrl" onclick="sendKey('Right')">&rarr;</button>
                <button class="ctrl" onclick="sendKey('Enter')" style="background: #28a745; color: #fff;">Enter</button>
            </div>
        </div>

        <form id="inputForm" onsubmit="sendCheck(event)">
            <input type="hidden" id="token" value="{{ token_value }}">
            <textarea id="cmd" placeholder="Message Marvin..." autofocus rows="1"></textarea>
            <button type="submit" style="height: 44px; flex-shrink: 0;">Send</button>
        </form>

        <div class="status" id="status"></div>

        <div class="links" id="footer-links">
            <button id="toggle-btn" class="ctrl" onclick="toggleMode()">Switch to Interactive Terminal</button>
            <div class="links-row">
                <a href="/onboard">Configure</a>
                <a href="/memory">Memory Explorer</a>
            </div>
        </div>
    </footer>

    <script>
    {% raw %}
        const ttydUrl = "http://" + window.location.hostname + ":" + {% endraw %}"{{ ttyd_port }}"{% raw %};

        // Token Logic
        const urlParams = new URLSearchParams(window.location.search);
        const urlToken = urlParams.get('token');
        if (urlToken) {
            window.history.replaceState({}, document.title, window.location.pathname);
            localStorage.setItem('marvin_token', urlToken);
        }

        const getToken = () => {
             const inVal = document.getElementById('token').value;
             if (inVal && inVal.length > 20 && !inVal.includes('{{')) return inVal;
             return localStorage.getItem('marvin_token') || "";
        };

        // Auto-Resize Textarea
        const tx = document.getElementById('cmd');
        tx.addEventListener("input", function() {
            this.style.height = '44px';
            this.style.height = Math.min(this.scrollHeight, 100) + "px";
        });

        // Polling Output
        const outputDiv = document.getElementById('output');
        const ansi_up = new AnsiUp();
        async function fetchOutput() {
            if (document.getElementById('simple-mode').style.display === 'none') return;
            try {
                const res = await fetch('/read?token=' + encodeURIComponent(getToken()));
                if (res.ok) {
                    const rawText = await res.text();

                    // Fixed Scroll Calculation
                    const isAtBottom = (outputDiv.scrollHeight - outputDiv.scrollTop - outputDiv.clientHeight < 40);

                    outputDiv.innerHTML = ansi_up.ansi_to_html(rawText);

                    if (isAtBottom) {
                        outputDiv.scrollTop = outputDiv.scrollHeight;
                    }
                }
            } catch (e) {}
        }

        function toggleMode() {
            const simple = document.getElementById('simple-mode');
            const terminal = document.getElementById('terminal-mode');
            const simpleCtrls = document.getElementById('simple-controls');
            const inputForm = document.getElementById('inputForm');
            const footerLinks = document.getElementById('footer-links');
            const footerStatus = document.getElementById('status');
            const toggle = document.getElementById('toggle-btn');
            const frame = document.getElementById('ttyd-frame');

            if (simple.style.display === 'none') {
                simple.style.display = 'flex';
                terminal.style.display = 'none';
                simpleCtrls.style.display = 'flex';
                document.getElementById('terminal-controls').style.display = 'none';
                document.getElementById('keys-toggle-btn').style.display = 'none';
                inputForm.style.display = 'flex';
                footerLinks.classList.remove('minimal');
                footerStatus.style.display = 'block';
                toggle.textContent = "Switch to Interactive Terminal";
                localStorage.setItem('marvin_view', 'simple');
                frame.src = "";
            } else {
                simple.style.display = 'none';
                terminal.style.display = 'flex';
                simpleCtrls.style.display = 'none';
                // Keys hidden by default, toggle shown
                document.getElementById('terminal-controls').style.display = 'none';
                document.getElementById('keys-toggle-btn').style.display = 'block';
                inputForm.style.display = 'none';
                footerLinks.classList.add('minimal');
                footerStatus.style.display = 'none';
                toggle.textContent = "Switch to Simple View";
                localStorage.setItem('marvin_view', 'terminal');
                frame.src = ttydUrl;
            }
        }

        function toggleKeys() {
            const keys = document.getElementById('terminal-controls');
            const btn = document.getElementById('keys-toggle-btn');
            if (keys.style.display === 'none') {
                keys.style.display = 'flex';
                btn.textContent = "Hide Keyboard Controls ⌨️";
                btn.style.color = "#fff";
                btn.style.background = "#444";
            } else {
                keys.style.display = 'none';
                btn.textContent = "Show Keyboard Controls ⌨️";
                btn.style.color = "#aaa";
                btn.style.background = "#333";
            }
        }

        const savedView = localStorage.getItem('marvin_view');
        if (savedView === 'terminal') toggleMode();

        setInterval(fetchOutput, 1000);
        fetchOutput();

        async function postData(payload) {
            const status = document.getElementById('status');
            status.textContent = "Syncing...";
            payload.token = getToken();
            try {
                const res = await fetch('/inject', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                if (res.ok) {
                    status.textContent = "Success";
                    setTimeout(() => status.textContent = "", 1000);
                    setTimeout(fetchOutput, 100);
                    return true;
                } else {
                    const err = await res.json();
                    status.textContent = "Error: " + (err.error || "Denied");
                    return false;
                }
            } catch (err) {
                status.textContent = "Offline";
                return false;
            }
        }

        async function sendCheck(e) {
            e.preventDefault();
            const cmd = document.getElementById('cmd');
            if (!cmd.value.trim()) return;
            if (await postData({ text: cmd.value })) {
                cmd.value = "";
                cmd.style.height = "44px";
            }
        }

        async function sendKey(keyName) { await postData({ key: keyName }); }

        tx.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey && window.innerWidth > 600) {
                e.preventDefault();
                sendCheck(e);
            }
        });
    {% endraw %}
    </script>
</body>
</html>
"""

ONBOARDING_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Configure Marvin</title>
    <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=0">
    <style>
        :root { --primary: #dcb158; --bg: #1a1a1a; --surface: #333; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: var(--bg); color: #fff; padding: 20px;
            display: flex; flex-direction: column; align-items: center; margin: 0;
        }
        h1 { color: var(--primary); margin-bottom: 25px; font-size: 1.5rem; }
        form { width: 100%; max-width: 450px; }
        label { display: block; margin-top: 18px; margin-bottom: 6px; color: #aaa; font-size: 14px; font-weight: 500; }

        input, textarea, select {
            width: 100%; padding: 12px; border-radius: 10px; border: 1px solid #444;
            background: var(--surface); color: #fff; font-size: 16px; box-sizing: border-box;
        }
        textarea { height: 100px; resize: vertical; }

        .token-group { display: flex; gap: 8px; margin-bottom: 0; }
        .token-group input { flex: 1; }
        .token-group button {
            width: auto; margin: 0; padding: 0 15px; font-size: 13px;
            background: #444; color: #fff; border-radius: 10px;
        }

        .submit-btn {
            margin-top: 30px; width: 100%; padding: 15px; border-radius: 12px;
            border: none; background: var(--primary); color: #000;
            font-weight: 800; font-size: 16px; cursor: pointer;
        }

        hr { width:100%; max-width:450px; border: 0; border-top: 1px solid #333; margin: 40px 0; }

        .system-controls {
            width: 100%; max-width: 450px; display: grid;
            grid-template-columns: 1fr 1fr; gap: 10px;
        }
        .system-controls button {
            padding: 12px; border-radius: 10px; border: none;
            font-weight: 600; font-size: 14px; cursor: pointer;
        }
        .full-width { grid-column: span 2; }
        .btn-restart { background: var(--primary); color: #000; }
        .btn-git { background: #444; color: #fff; }
        .btn-reboot { background: #a33; color: #fff; }
        .btn-shutdown { background: #800; color: #fff; }

        .status { margin-top: 20px; font-size: 14px; color: var(--primary); text-align: center; font-weight: 500; }
        .back-link { margin-top: 30px; font-size: 14px; color: #666; text-decoration: none; }

        @media (max-width: 500px) {
            .system-controls { grid-template-columns: 1fr; }
            .full-width { grid-column: span 1; }
        }
    </style>
</head>
<body>
    <h1>Configure Marvin</h1>
    <form onsubmit="saveConfig(event)">
        <label>Access Token</label>
        <div class="token-group">
            <input type="password" id="token" placeholder="Your Token" value="{{ token_value }}">
            <button type="button" onclick="toggleToken()">Show</button>
            <button type="button" onclick="copyToken()">Copy</button>
        </div>

        <label>Your Name</label>
        <input type="text" id="name" placeholder="E.g. Danny">

        <label>Role</label>
        <input type="text" id="role" placeholder="Designer, Developer...">

        <label>Goals & Focus</label>
        <textarea id="goals" placeholder="- Finish the Raspberry Pi project\n- Keep health first..."></textarea>

        <label>Default Model</label>
        <select id="model">
            <option value="haiku">Claude 4.5 Haiku (Fast)</option>
            <option value="sonnet">Claude 4.5 Sonnet (Pro)</option>
            <option value="opus">Claude 4 Opus (Strong)</option>
        </select>

        <label>Automation Level</label>
        <select id="permissions">
            <option value="default">Ask for Confirmation (Safe)</option>
            <option value="auto">Auto-Approve Everything (Fast)</option>
        </select>

        <button type="submit" class="submit-btn">Save Preferences</button>
    </form>

    <div class="status" id="status"></div>

    <hr>

    <h2 style="color: #666; font-size: 1.1rem; margin-bottom: 15px;">Hardware & Session</h2>
    <div class="system-controls">
        <button class="btn-restart full-width" onclick="sendSystemAction('restart-marvin')">Restart Session</button>
        <button class="btn-git full-width" onclick="sendSystemAction('git-pull')">Update Software (Git Pull)</button>
        <button class="btn-reboot" onclick="confirmAction('reboot')">Reboot Pi</button>
        <button class="btn-shutdown" onclick="confirmAction('shutdown')">Shutdown</button>
    </div>

    <a href="/" class="back-link">&larr; Back to Dashboard</a>

    <script>
    {% raw %}
        const storedToken = localStorage.getItem('marvin_token');
        if (storedToken) document.getElementById('token').value = storedToken;

        function toggleToken() {
            const t = document.getElementById('token');
            t.type = t.type === 'password' ? 'text' : 'password';
        }

        async function copyToken() {
            const t = document.getElementById('token');
            try {
                await navigator.clipboard.writeText(t.value);
                alert("Copied!");
            } catch (err) {
                t.select(); document.execCommand('copy'); alert("Selected! Use Ctrl+C");
            }
        }

        async function saveConfig(e) {
            e.preventDefault();
            const status = document.getElementById('status');
            const data = {
                token: document.getElementById('token').value,
                name: document.getElementById('name').value,
                role: document.getElementById('role').value,
                goals: document.getElementById('goals').value,
                model: document.getElementById('model').value,
                permissions: document.getElementById('permissions').value
            };
            status.textContent = "Syncing...";
            try {
                const res = await fetch('/save-config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                if (res.ok) {
                    status.textContent = "Configuration Applied!";
                    localStorage.setItem('marvin_token', data.token);
                } else {
                    const err = await res.json();
                    status.textContent = "Sync Failed: " + (err.error || "Bad Token");
                }
            } catch (err) { status.textContent = "Server Unreachable"; }
        }

        async function confirmAction(action) {
            if (confirm("Execute system " + action + "?")) await sendSystemAction(action);
        }

        async function sendSystemAction(action) {
            const status = document.getElementById('status');
            const token = document.getElementById('token').value || localStorage.getItem('marvin_token');
            status.textContent = "Requesting " + action + "...";
            try {
                const res = await fetch('/system-action', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ token: token, action: action })
                });
                const data = await res.json();
                status.textContent = res.ok ? "Success" : "Error: " + data.error;
            } catch (err) { status.textContent = "Failed"; }
        }
    {% endraw %}
    </script>
</body>
</html>
"""

MEMORY_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Marvin Memory</title>
    <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=0">
    <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
    <style>
        :root { --primary: #dcb158; --bg: #121212; --panel: #1a1a1a; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: var(--bg); color: #ccc; margin: 0; display: flex; height: 100vh; overflow: hidden;
        }

        #sidebar {
            width: 280px; background: var(--panel); border-right: 1px solid #333;
            padding: 20px; box-sizing: border-box; display: flex; flex-direction: column;
            transition: transform 0.3s ease;
        }

        #content { flex: 1; padding: 30px; overflow-y: auto; background: var(--bg); position: relative; }

        h1 { color: var(--primary); margin: 0 0 20px 0; font-size: 1.3rem; }
        ul { list-style: none; padding: 0; margin: 0; }
        li {
            padding: 12px; cursor: pointer; border-radius: 8px; color: #888;
            transition: 0.2s; margin-bottom: 4px; font-size: 14px;
        }
        li:hover { background: #222; color: #fff; }
        li.active { background: var(--primary); color: #000; font-weight: 700; }

        #mobile-toggle {
            display: none; position: fixed; bottom: 20px; right: 20px;
            width: 56px; height: 56px; border-radius: 28px; background: var(--primary);
            color: #000; border: none; font-size: 24px; box-shadow: 0 4px 12px rgba(0,0,0,0.5);
            z-index: 100; align-items: center; justify-content: center;
        }

        .back { color: #555; text-decoration: none; margin-top: auto; font-size: 13px; padding-top: 20px; }

        #markdown { max-width: 800px; margin: 0 auto; line-height: 1.6; }
        #markdown h1, #markdown h2 { color: var(--primary); border-bottom: 1px solid #333; padding-bottom: 8px; }
        #markdown code { background: #333; padding: 2px 6px; border-radius: 4px; font-family: monospace; font-size: 0.9em; }
        #markdown pre { background: #1a1a1a; padding: 15px; border-radius: 10px; overflow-x: auto; border: 1px solid #333; }
        #markdown a { color: var(--primary); }
        #markdown blockquote { border-left: 4px solid var(--primary); margin: 0; padding-left: 20px; color: #aaa; }

        @media (max-width: 768px) {
            #sidebar {
                position: fixed; top: 0; left: 0; bottom: 0; z-index: 80;
                transform: translateX(-100%); width: 260px;
            }
            #sidebar.open { transform: translateX(0); box-shadow: 10px 0 30px rgba(0,0,0,0.5); }
            #content { padding: 20px; padding-top: 60px; }
            #mobile-toggle { display: flex; }
            h1 { font-size: 1.1rem; }
        }
    </style>
</head>
<body>
    <input type="hidden" id="token-fallback" value="{{ token_value }}">
    <button id="mobile-toggle" onclick="toggleSidebar()">📂</button>

    <div id="sidebar">
        <h1>Memory Access</h1>
        <ul id="fileList">Loading...</ul>
        <a href="/" class="back">&larr; Exit Explorer</a>
    </div>

    <div id="content">
        <div id="markdown">Select a file from the list to explore Marvin's persistent state.</div>
    </div>

    <script>
    {% raw %}
        // Token Logic
        const urlParams = new URLSearchParams(window.location.search);
        const urlToken = urlParams.get('token');
        if (urlToken) {
            localStorage.setItem('marvin_token', urlToken);
            // Clean URL
            window.history.replaceState({}, document.title, window.location.pathname);
        }

        const getToken = () => {
             const fb = document.getElementById('token-fallback').value;
             if (fb && fb.length > 20 && !fb.includes('{{')) return fb;
             return localStorage.getItem('marvin_token') || "";
        }

        const token = getToken();
        const fileList = document.getElementById('fileList');
        const markdown = document.getElementById('markdown');
        const sidebar = document.getElementById('sidebar');

        function toggleSidebar() { sidebar.classList.toggle('open'); }

        async function loadFiles() {
            try {
                const res = await fetch('/api/memory/list?token=' + (token || ""));
                if (!res.ok) throw new Error();
                const files = await res.json();
                fileList.innerHTML = "";
                files.forEach(f => {
                    const li = document.createElement('li');
                    li.textContent = f;
                    li.onclick = () => {
                        loadFile(f, li);
                        if (window.innerWidth <= 768) toggleSidebar();
                    };
                    fileList.appendChild(li);
                });
            } catch (e) { fileList.innerHTML = "List unavailable (Auth required)"; }
        }

        async function loadFile(filename, el) {
            document.querySelectorAll('li').forEach(l => l.classList.remove('active'));
            el.classList.add('active');
            markdown.innerHTML = "<i>Reading...</i>";
            try {
                const res = await fetch('/api/memory/read?file=' + filename + '&token=' + (token || ""));
                if (!res.ok) throw new Error();
                const text = await res.text();
                markdown.innerHTML = marked.parse(text);
                document.getElementById('content').scrollTop = 0;
            } catch (e) { markdown.innerHTML = "Error loading content."; }
        }

        loadFiles();
    {% endraw %}
    </script>
</body>
</html>
"""
