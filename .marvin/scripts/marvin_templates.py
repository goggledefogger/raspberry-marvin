HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Marvin Remote</title>
    <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=0">
    <script src="https://cdn.jsdelivr.net/npm/ansi_up@5.1.0/ansi_up.min.js"></script>
    <style>
        :root { --primary: #dcb158; --bg: #121212; --surface: #1e1e1e; --text: #fff; --text-dim: #ccc; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            background: var(--bg); color: var(--text); padding: 15px;
            display: flex; flex-direction: column; align-items: center;
            height: 100vh; height: -webkit-fill-available; box-sizing: border-box; margin: 0;
            overflow: hidden;
        }
        h1 { color: var(--primary); margin: 0 0 10px 0; font-size: 1.5rem; flex-shrink: 0; }

        #simple-mode { display: flex; flex-direction: column; align-items: center; width: 100%; flex: 1; min-height: 0; }

        #output {
            flex: 1; width: 100%; max-width: 800px;
            background: var(--surface); border: 1px solid #333; border-radius: 12px;
            padding: 12px; overflow-y: auto; overflow-x: auto;
            white-space: pre; font-family: "Menlo", "Monaco", "Courier New", monospace;
            font-size: 12px; margin-bottom: 15px; box-sizing: border-box;
            line-height: 1.4; color: var(--text-dim);
        }

        .controls {
            width: 100%; max-width: 800px; display: flex; flex-wrap: wrap;
            gap: 8px; margin-bottom: 12px; justify-content: center; flex-shrink: 0;
        }
        .controls button { flex: 1; min-width: 60px; height: 44px; padding: 0; }

        form { width: 100%; max-width: 800px; display: flex; gap: 10px; align-items: flex-end; flex-shrink: 0; }
        textarea {
            flex: 1; min-height: 44px; max-height: 150px; padding: 12px;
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

        #terminal-mode {
            display: none; width: 100%; max-width: 1000px;
            flex-grow: 1; flex-shrink: 1; flex-basis: 0%; /* Explictly grow to fill */
            min-height: 100px; /* Minimum useful height */
            flex-direction: column;
            border: 1px solid #333; border-radius: 12px; overflow: hidden;
            background: #000; position: relative; margin-bottom: 10px;
        }

        #terminal-auth-hint {
            position: absolute; top: 0; left: 0; right: 0;
            background: rgba(220, 177, 88, 0.95); color: #000;
            padding: 10px; font-size: 12px; text-align: center;
            z-index: 10; font-weight: bold; backdrop-filter: blur(4px);
        }

        #ttyd-frame { width: 100%; flex: 1; border: none; min-height: 0; }

        .status { margin-top: 5px; font-size: 12px; opacity: 0.8; height: 15px; text-align: center; flex-shrink: 0; }
        .links { margin-top: 5px; text-align: center; width: 100%; flex-shrink: 0; }
        .links a { color: #888; text-decoration: none; margin: 0 15px; font-size: 14px; }

        @media (max-width: 600px) {
            body { padding: 10px; }
            h1 { font-size: 1.2rem; }
            #output { font-size: 11px; padding: 8px; border-radius: 8px; }
            .controls button { height: 50px; font-size: 1.2rem; }
            textarea { border-radius: 8px; }
            button { border-radius: 8px; }
            .links a { display: inline-block; margin: 10px 10px; }
        }
    </style>
</head>
<body>
    <h1>Marvin Remote</h1>

    <div id="simple-mode">
        <div id="output">Loading session...</div>

        <div class="controls">
            <button class="ctrl" onclick="sendKey('Up')">&uarr;</button>
            <button class="ctrl" onclick="sendKey('Down')">&darr;</button>
            <button class="ctrl" onclick="sendKey('Escape')">Esc</button>
            <button class="ctrl" onclick="sendKey('C-c')">^C</button>
            <button class="ctrl" onclick="sendKey('Enter')" style="background: #28a745; color: #fff; flex: 2;">Enter</button>
        </div>

        <form id="inputForm" onsubmit="sendCheck(event)">
            <input type="hidden" id="token" value="{{ token_value }}">
            <textarea id="cmd" placeholder="Message Marvin..." autofocus rows="1"></textarea>
            <button type="submit" style="height: 44px;">Send</button>
        </form>
    </div>

    <div id="terminal-mode">
        <div id="terminal-auth-hint">
            🔒 Login: <code>marvin</code> / <code>[Your Token]</code>
            <button onclick="this.parentElement.style.display='none'" style="display:inline; margin-left: 8px; padding: 4px 8px; font-size: 10px; background: #000; color: #fff; border-radius: 4px;">Hide</button>
        </div>
        <iframe id="ttyd-frame" src="" style="width: 100%; flex: 1; border: none;"></iframe>
    </div>

    <div class="status" id="status"></div>
    <div class="links">
        <button id="toggle-btn" class="ctrl" onclick="toggleMode()" style="background: #333; margin: 0 auto 10px auto; width: 100%; max-width: 300px;">Switch to Interactive Terminal</button>
        <div>
            <a href="/onboard">Configure</a>
            <a href="/memory">Memory Explorer</a>
        </div>
    </div>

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
             // Check if it's a real token (not a jinja placeholder)
             if (inVal && inVal.length > 20 && !inVal.includes('{{')) return inVal;
             return localStorage.getItem('marvin_token') || "";
        };

        // Auto-Resize Textarea
        const tx = document.getElementById('cmd');
        tx.addEventListener("input", function() {
            this.style.height = '44px';
            this.style.height = Math.min(this.scrollHeight, 150) + "px";
        });

        // Polling Output
        const outputDiv = document.getElementById('output');
        const ansi_up = new AnsiUp();
        async function fetchOutput() {
            if (document.getElementById('simple-mode').style.display === 'none') return;
            try {
                const res = await fetch('/read');
                if (res.ok) {
                    const rawText = await res.text();
                    const isAtBottom = (outputDiv.scrollTop + outputDiv.clientHeight >= outputDiv.scrollHeight - 50);
                    outputDiv.innerHTML = ansi_up.ansi_to_html(rawText);
                    if (isAtBottom) outputDiv.scrollTop = outputDiv.scrollHeight;
                }
            } catch (e) {}
        }

        function toggleMode() {
            const simple = document.getElementById('simple-mode');
            const terminal = document.getElementById('terminal-mode');
            const toggle = document.getElementById('toggle-btn');
            const frame = document.getElementById('ttyd-frame');

            if (simple.style.display === 'none') {
                simple.style.display = 'flex';
                terminal.style.display = 'none';
                toggle.textContent = "Switch to Interactive Terminal";
                localStorage.setItem('marvin_view', 'simple');
                frame.src = "";
            } else {
                simple.style.display = 'none';
                terminal.style.display = 'flex'; // This triggers vertical flex growth
                toggle.textContent = "Switch to Simple View";
                localStorage.setItem('marvin_view', 'terminal');
                frame.src = ttydUrl;

                // Debugging: help visualize if the frame is actually receiving size
                console.log('Terminal Mode active. Container height:', terminal.offsetHeight);
            }
        }

        const savedView = localStorage.getItem('marvin_view');
        if (savedView === 'terminal') toggleMode();

        setInterval(fetchOutput, 1000);
        fetchOutput();

        async function postData(payload) {
            const status = document.getElementById('status');
            status.textContent = "Sending...";
            payload.token = getToken();
            try {
                const res = await fetch('/inject', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                if (res.ok) {
                    status.textContent = "Sent!";
                    setTimeout(() => status.textContent = "", 800);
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
