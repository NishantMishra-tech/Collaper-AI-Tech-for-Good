# ui_templates.py - Collaper AI Complete UI with 6 Modes, Continuous Mic & History Controls

def get_main_html():
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Collaper AI</title>
<style>
  :root {
    --bg: #ffffff;
    --sidebar-bg: #f8f9fb;
    --text: #111827;
    --muted: #6b7280;
    --border: #e5e7eb;
    --dark-pill: #131826;
    --accent: #6366f1;
    --incognito-bg: #18181b;
    --incognito-text: #f4f4f5;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }
  body { background: var(--bg); color: var(--text); height: 100vh; display: flex; overflow: hidden; transition: background 0.25s, color 0.25s; }
  body.incognito { --bg: #121318; --sidebar-bg: #1a1c23; --text: #f3f4f6; --muted: #9ca3af; --border: #2e323d; }

  /* Sidebar */
  #sidebar {
    width: 270px; background: var(--sidebar-bg); border-right: 1px solid var(--border);
    display: flex; flex-direction: column; padding: 14px; transition: margin-left 0.25s ease;
    z-index: 50;
  }
  #sidebar.collapsed { margin-left: -270px; }
  .sb-top { display: flex; gap: 8px; margin-bottom: 12px; }
  .btn-new {
    flex: 1; background: var(--dark-pill); color: #fff; border: none; border-radius: 10px;
    padding: 9px 12px; font-weight: 600; cursor: pointer; font-size: 13px;
  }
  .btn-clear-all {
    background: #fee2e2; color: #b91c1c; border: 1px solid #fecaca; border-radius: 10px;
    padding: 9px 10px; font-weight: 600; cursor: pointer; font-size: 12px;
  }
  .btn-clear-all:hover { background: #fecaca; }
  #history-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
  .hist-item {
    display: flex; align-items: center; justify-content: space-between;
    padding: 8px 10px; border-radius: 8px; cursor: pointer; font-size: 13px;
    border: 1px solid transparent;
  }
  .hist-item:hover { background: rgba(99,102,241,0.08); border-color: var(--border); }
  .hist-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; }
  .hist-del {
    background: none; border: none; color: #ef4444; font-weight: bold; cursor: pointer;
    padding: 2px 6px; border-radius: 6px; font-size: 13px;
  }
  .hist-del:hover { background: rgba(239,68,68,0.15); }

  /* Main Area */
  #main { flex: 1; display: flex; flex-direction: column; position: relative; overflow: hidden; }
  header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 16px 24px;
  }
  .header-left { display: flex; align-items: center; gap: 10px; }
  .pill-btn {
    background: var(--dark-pill); color: #fff; border: none; border-radius: 10px;
    padding: 8px 14px; font-size: 13px; font-weight: 600; cursor: pointer;
    display: inline-flex; align-items: center; gap: 6px;
  }
  .pill-btn.back-btn { background: #ef4444; display: none; }
  .mode-badge {
    background: #eef2ff; color: #4338ca; padding: 6px 12px; border-radius: 999px;
    font-size: 12px; font-weight: 700; display: none;
  }
  body.incognito .mode-badge { background: #312e81; color: #c7d2fe; }
  .brand-logo {
    padding: 6px 16px; border-radius: 12px; font-weight: 800; font-size: 18px;
    background: #fff; color: #7c3aed; border: 2px solid #e9d5ff;
    box-shadow: 0 2px 10px rgba(124,58,237,0.12);
  }

  /* Chat & Welcome Container */
  #content-scroll { flex: 1; overflow-y: auto; padding: 10px 24px 140px; display: flex; flex-direction: column; align-items: center; }
  #welcome-view { max-width: 780px; width: 100%; text-align: center; margin-top: 6vh; }
  #welcome-view h1 { font-size: 28px; font-weight: 800; margin-bottom: 26px; }
  .cards-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 24px; }
  .quick-card {
    background: var(--dark-pill); color: #fff; padding: 16px; border-radius: 14px;
    text-align: left; cursor: pointer; font-size: 13px; font-weight: 600;
    border: 1.5px solid transparent;
    background-image: linear-gradient(var(--dark-pill), var(--dark-pill)), linear-gradient(90deg, #ec4899, #8b5cf6, #10b981);
    background-origin: border-box; background-clip: padding-box, border-box;
    transition: transform 0.15s;
  }
  .quick-card:hover { transform: translateY(-2px); }

  /* Mode Panels */
  .mode-panel {
    display: none; max-width: 820px; width: 100%; background: var(--sidebar-bg);
    border: 1px solid var(--border); border-radius: 16px; padding: 18px; margin-bottom: 18px;
  }
  .mode-panel h3 { font-size: 16px; margin-bottom: 10px; }
  .panel-row { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 10px; }
  .panel-input, .panel-select, .panel-textarea {
    padding: 9px 12px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--bg); color: var(--text); font-size: 13px;
  }
  .panel-input { flex: 1; min-width: 160px; }
  .panel-textarea { width: 100%; min-height: 80px; resize: vertical; }
  .action-btn {
    background: #4f46e5; color: #fff; border: none; border-radius: 10px;
    padding: 9px 16px; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none;
    display: inline-flex; align-items: center; gap: 6px;
  }
  .action-btn.green { background: #059669; }
  .action-btn.dark { background: var(--dark-pill); }
  #map-frame { width: 100%; height: 300px; border: 0; border-radius: 12px; margin-top: 10px; }

  /* Chat Messages */
  #chat-box { max-width: 820px; width: 100%; display: flex; flex-direction: column; gap: 14px; }
  .msg { padding: 13px 16px; border-radius: 14px; max-width: 85%; line-height: 1.5; font-size: 14px; white-space: pre-wrap; }
  .msg.user { align-self: flex-end; background: #4f46e5; color: #fff; }
  .msg.ai { align-self: flex-start; background: var(--sidebar-bg); border: 1px solid var(--border); }
  .msg img { max-width: 100%; border-radius: 10px; margin-top: 8px; }

  /* Floating Input Bar */
  .input-dock {
    position: absolute; bottom: 20px; left: 50%; transform: translateX(-50%);
    width: calc(100% - 48px); max-width: 780px; z-index: 40;
  }
  .input-pill {
    display: flex; align-items: center; gap: 8px; padding: 8px 12px;
    border-radius: 999px; background: var(--bg);
    border: 2px solid transparent;
    background-image: linear-gradient(var(--bg), var(--bg)), linear-gradient(90deg, #f43f5e, #a855f7, #10b981, #f59e0b);
    background-origin: border-box; background-clip: padding-box, border-box;
    box-shadow: 0 8px 25px rgba(0,0,0,0.08);
  }
  .icon-btn {
    width: 34px; height: 34px; border-radius: 50%; border: none; background: transparent;
    color: var(--text); font-size: 18px; cursor: pointer; display: flex; align-items: center; justify-content: center;
  }
  .icon-btn:hover { background: rgba(0,0,0,0.06); }
  .icon-btn.recording { background: #fee2e2; color: #dc2626; animation: pulse 1.1s infinite; }
  @keyframes pulse { 0%,100% { transform: scale(1); } 50% { transform: scale(1.12); } }
  .modes-trigger {
    background: #eef2ff; color: #4338ca; border: none; border-radius: 999px;
    padding: 6px 12px; font-size: 12px; font-weight: 700; cursor: pointer;
  }
  #prompt-input {
    flex: 1; border: none; outline: none; background: transparent; color: var(--text); font-size: 14px;
  }
  #send-btn {
    width: 36px; height: 36px; border-radius: 50%; border: none; background: var(--dark-pill);
    color: #fff; cursor: pointer; font-size: 16px;
  }

  /* Plus & Modes Popover Menu */
  #plus-menu {
    position: absolute; bottom: 64px; left: 10px; width: 270px;
    background: var(--bg); border: 1px solid var(--border); border-radius: 16px;
    box-shadow: 0 12px 30px rgba(0,0,0,0.14); padding: 8px; display: none; flex-direction: column; gap: 4px;
  }
  #plus-menu.open { display: flex; }
  .menu-item {
    display: flex; align-items: center; gap: 10px; padding: 9px 12px; border-radius: 10px;
    border: none; background: transparent; color: var(--text); font-size: 13px; font-weight: 600;
    cursor: pointer; text-align: left;
  }
  .menu-item:hover { background: rgba(99,102,241,0.1); }
  .menu-divider { height: 1px; background: var(--border); margin: 4px 0; }
  #mic-status { font-size: 11px; color: #dc2626; text-align: center; margin-bottom: 4px; font-weight: 600; display: none; }
</style>
</head>
<body>

<aside id="sidebar" class="collapsed">
  <div class="sb-top">
    <button class="btn-new" onclick="newChat()">+ New Chat</button>
    <button class="btn-clear-all" onclick="clearAllHistory()">Delete All</button>
  </div>
  <div id="history-list"></div>
</aside>

<main id="main">
  <header>
    <div class="header-left">
      <button class="pill-btn" onclick="toggleSidebar()">☰ History</button>
      <button id="back-btn" class="pill-btn back-btn" onclick="exitMode()">← Back to Collaper AI</button>
      <span id="mode-badge" class="mode-badge">Mode</span>
    </div>
    <div class="brand-logo">Collaper</div>
  </header>

  <div id="content-scroll">
    <!-- MODE 1: STOCK MARKET -->
    <section id="panel-stock" class="mode-panel">
      <h3>📈 Stock Market Analyzer (Live Quotes & Buy/Sell Insights)</h3>
      <div class="panel-row">
        <input id="stock-symbol" class="panel-input" placeholder="Enter Ticker (e.g. RELIANCE.NS, TCS.NS, AAPL, NVDA)">
        <button class="action-btn green" onclick="checkLiveStock()">Live Price</button>
        <button class="action-btn" onclick="askStockAdvice()">AI Buy/Sell Analysis</button>
      </div>
      <div id="stock-result" style="font-size:13px; font-weight:600; color:#059669;"></div>
    </section>

    <!-- MODE 2: APP BUILDER -->
    <section id="panel-builder" class="mode-panel">
      <h3>🛠️ Collaper App Builder + Google AI Studio</h3>
      <div class="panel-row">
        <a href="https://aistudio.google.com/" target="_blank" class="action-btn">Open Google AI Studio ↗</a>
        <button class="action-btn dark" onclick="quickPrompt('Build a complete single-file Python/HTML app for: ')">Generate Code Here</button>
      </div>
    </section>

    <!-- MODE 3: MAPS (ONLINE & OFFLINE) -->
    <section id="panel-maps" class="mode-panel">
      <h3>🗺️ Maps Explorer (Online Interactive + Offline Cache)</h3>
      <div class="panel-row">
        <input id="map-query" class="panel-input" placeholder="Search city, landmark, or route (e.g. Ankleshwar, Gujarat)">
        <button class="action-btn" onclick="searchMap()">Search Online Map</button>
        <button class="action-btn dark" onclick="saveOfflineMap()">Save Offline Route</button>
      </div>
      <iframe id="map-frame" src="https://www.openstreetmap.org/export/embed.html?bbox=72.95%2C21.58%2C73.06%2C21.66&layer=mapnik"></iframe>
      <div id="offline-maps-box" style="margin-top:8px; font-size:12px;"></div>
    </section>

    <!-- MODE 4: EDUCATION + EDUREV -->
    <section id="panel-education" class="mode-panel">
      <h3>🎓 Education Hub (Classes 1–12 • Notes, Videos & EduRev)</h3>
      <div class="panel-row">
        <select id="edu-class" class="panel-select">
          <option value="Class 7">Class 7</option>
          <option value="Class 1">Class 1</option><option value="Class 2">Class 2</option>
          <option value="Class 3">Class 3</option><option value="Class 4">Class 4</option>
          <option value="Class 5">Class 5</option><option value="Class 6">Class 6</option>
          <option value="Class 8">Class 8</option><option value="Class 9">Class 9</option>
          <option value="Class 10">Class 10</option><option value="Class 11">Class 11</option>
          <option value="Class 12">Class 12</option>
        </select>
        <select id="edu-subject" class="panel-select">
          <option value="Science">Science</option>
          <option value="Mathematics">Mathematics</option>
          <option value="Social Science">Social Science</option>
          <option value="English">English</option>
          <option value="Hindi">Hindi</option>
          <option value="Computer Science">Computer Science</option>
        </select>
        <input id="edu-topic" class="panel-input" placeholder="Chapter or topic name...">
      </div>
      <div class="panel-row">
        <button class="action-btn" onclick="generateStudyNotes()">Generate Notes & PDF</button>
        <a href="https://edurev.in/" target="_blank" class="action-btn green">Open EduRev ↗</a>
        <button class="action-btn dark" onclick="searchEduVideos()">Find Study Videos</button>
      </div>
    </section>

    <!-- MODE 5: DOCUMENT CREATOR (PDF, WORD, PPT, EXCEL) -->
    <section id="panel-docs" class="mode-panel">
      <h3>📄 Document Studio (PDF, Word .docx, PowerPoint .pptx, Excel .xlsx)</h3>
      <div class="panel-row">
        <select id="doc-type" class="panel-select">
          <option value="pdf">PDF Document (.pdf)</option>
          <option value="docx">Word Document (.docx)</option>
          <option value="pptx">PowerPoint Presentation (.pptx)</option>
          <option value="xlsx">Excel Spreadsheet (.xlsx)</option>
        </select>
        <input id="doc-title" class="panel-input" placeholder="Document Title...">
      </div>
      <textarea id="doc-content" class="panel-textarea" placeholder="Write content or leave blank to auto-generate with Gemini AI..."></textarea>
      <div class="panel-row" style="margin-top:8px;">
        <button class="action-btn green" onclick="buildDocument()">Create & Download File</button>
      </div>
      <div id="doc-status" style="font-size:13px; font-weight:600; margin-top:6px;"></div>
    </section>

    <!-- WELCOME VIEW -->
    <div id="welcome-view">
      <h1>Hello, how can Collaper AI help?</h1>
      <div class="cards-grid">
        <div class="quick-card" onclick="selectMode('stock')">📈 Stock Market<br><small style="opacity:0.8;">Live prices & profitable picks</small></div>
        <div class="quick-card" onclick="selectMode('education')">🎓 Education (Class 1–12)<br><small style="opacity:0.8;">Notes, PDFs & EduRev</small></div>
        <div class="quick-card" onclick="selectMode('docs')">📄 PDF / Word / PPT / Excel<br><small style="opacity:0.8;">Create real office files</small></div>
      </div>
    </div>

    <div id="chat-box"></div>
  </div>

  <!-- FLOATING INPUT DOCK -->
  <div class="input-dock">
    <div id="mic-status">🎙️ Listening continuously... Click mic again to stop</div>
    <div id="plus-menu">
      <button class="menu-item" onclick="triggerFileUpload()">📎 Add files</button>
      <button class="menu-item" onclick="triggerImageGen()">🖼️ Create images</button>
      <div class="menu-divider"></div>
      <button class="menu-item" onclick="selectMode('stock')">📈 Stock Market</button>
      <button class="menu-item" onclick="selectMode('builder')">🛠️ App Builder (AI Studio)</button>
      <button class="menu-item" onclick="selectMode('maps')">🗺️ Maps (Online & Offline)</button>
      <button class="menu-item" onclick="selectMode('education')">🎓 Education (Class 1–12)</button>
      <button class="menu-item" onclick="selectMode('docs')">📄 Create PDF / Word / PPT / Excel</button>
      <button class="menu-item" onclick="toggleIncognito()">🕵️ Incognito Mode (No History)</button>
    </div>

    <div class="input-pill">
      <button class="icon-btn" title="More & Modes" onclick="togglePlusMenu()">+</button>
      <button class="modes-trigger" onclick="togglePlusMenu()">Modes</button>
      <button id="mic-btn" class="icon-btn" title="Voice Input (Continuous)" onclick="toggleMic()">🎙️</button>
      <input type="file" id="hidden-file" style="display:none" onchange="handleFileSelected(event)">
      <input id="prompt-input" placeholder="Ask Collaper AI anything..." onkeydown="if(event.key==='Enter') sendMessage()">
      <button id="send-btn" onclick="sendMessage()">→</button>
    </div>
  </div>
</main>

<script>
let currentMode = 'general';
let incognitoMode = false;
let currentChatId = null;
let imageModeNext = false;

// --- CONTINUOUS SPEECH RECOGNITION (Fixes 2-second cutoff) ---
let recognition = null;
let isRecording = false;
let finalTranscript = '';

function initSpeech() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) return null;
  const rec = new SpeechRec();
  rec.continuous = true;
  rec.interimResults = true;
  rec.lang = 'en-IN';

  rec.onresult = (event) => {
    let interim = '';
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const txt = event.results[i][0].transcript;
      if (event.results[i].isFinal) {
        finalTranscript += txt + ' ';
      } else {
        interim += txt;
      }
    }
    document.getElementById('prompt-input').value = (finalTranscript + interim).trim();
  };

  rec.onend = () => {
    // Auto-restart if user has not manually stopped recording
    if (isRecording) {
      try { rec.start(); } catch (e) {}
    } else {
      document.getElementById('mic-btn').classList.remove('recording');
      document.getElementById('mic-status').style.display = 'none';
    }
  };

  rec.onerror = (e) => {
    if (e.error === 'not-allowed' || e.error === 'service-not-allowed') {
      isRecording = false;
      alert('Microphone permission blocked. Please allow mic access in your browser.');
    }
  };
  return rec;
}

function toggleMic() {
  if (!recognition) recognition = initSpeech();
  if (!recognition) {
    alert('Speech recognition is not supported in this browser. Please use Chrome or Edge.');
    return;
  }
  if (!isRecording) {
    finalTranscript = document.getElementById('prompt-input').value ? document.getElementById('prompt-input').value + ' ' : '';
    isRecording = true;
    document.getElementById('mic-btn').classList.add('recording');
    document.getElementById('mic-status').style.display = 'block';
    try { recognition.start(); } catch (e) {}
  } else {
    isRecording = false;
    document.getElementById('mic-btn').classList.remove('recording');
    document.getElementById('mic-status').style.display = 'none';
    try { recognition.stop(); } catch (e) {}
  }
}

// --- UI & MODES ---
function toggleSidebar() {
  document.getElementById('sidebar').classList.toggle('collapsed');
  loadHistoryList();
}

function togglePlusMenu() {
  document.getElementById('plus-menu').classList.toggle('open');
}

function hideAllPanels() {
  document.querySelectorAll('.mode-panel').forEach(p => p.style.display = 'none');
}

function selectMode(mode) {
  document.getElementById('plus-menu').classList.remove('open');
  currentMode = mode;
  hideAllPanels();
  const backBtn = document.getElementById('back-btn');
  const badge = document.getElementById('mode-badge');
  backBtn.style.display = 'inline-flex';
  badge.style.display = 'inline-block';

  const names = {
    stock: '📈 Stock Market Mode',
    builder: '🛠️ App Builder Mode',
    maps: '🗺️ Maps Mode',
    education: '🎓 Education Mode',
    docs: '📄 Document Studio'
  };
  badge.textContent = names[mode] || mode;
  const panel = document.getElementById('panel-' + mode);
  if (panel) panel.style.display = 'block';
  if (mode === 'maps') renderOfflineMaps();
}

function exitMode() {
  currentMode = 'general';
  imageModeNext = false;
  hideAllPanels();
  document.getElementById('back-btn').style.display = 'none';
  if (!incognitoMode) {
    document.getElementById('mode-badge').style.display = 'none';
  } else {
    document.getElementById('mode-badge').textContent = '🕵️ Incognito Active';
  }
}

function toggleIncognito() {
  document.getElementById('plus-menu').classList.remove('open');
  incognitoMode = !incognitoMode;
  document.body.classList.toggle('incognito', incognitoMode);
  const badge = document.getElementById('mode-badge');
  const backBtn = document.getElementById('back-btn');
  if (incognitoMode) {
    badge.style.display = 'inline-block';
    badge.textContent = '🕵️ Incognito Mode (History Off)';
    backBtn.style.display = 'inline-flex';
    newChat();
  } else {
    exitMode();
  }
}

function triggerImageGen() {
  document.getElementById('plus-menu').classList.remove('open');
  imageModeNext = true;
  const inp = document.getElementById('prompt-input');
  inp.placeholder = 'Describe the image you want to create...';
  inp.focus();
}

function triggerFileUpload() {
  document.getElementById('plus-menu').classList.remove('open');
  document.getElementById('hidden-file').click();
}

function handleFileSelected(e) {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    const snippet = reader.result.slice(0, 3000);
    document.getElementById('prompt-input').value = `Analyze file (${file.name}): ` + snippet;
  };
  reader.readAsText(file);
}

// --- CHAT & MESSAGING ---
function appendMsg(role, text, imgUrl = null) {
  document.getElementById('welcome-view').style.display = 'none';
  const box = document.getElementById('chat-box');
  const div = document.createElement('div');
  div.className = 'msg ' + role;
  div.textContent = text;
  if (imgUrl) {
    const img = document.createElement('img');
    img.src = imgUrl;
    div.appendChild(img);
  }
  box.appendChild(div);
  document.getElementById('content-scroll').scrollTop = 999999;
}

async function sendMessage(customPrompt = null) {
  const inp = document.getElementById('prompt-input');
  const prompt = (customPrompt !== null ? customPrompt : inp.value).trim();
  if (!prompt) return;
  if (isRecording) toggleMic();
  inp.value = '';
  finalTranscript = '';

  appendMsg('user', prompt);

  if (imageModeNext || prompt.toLowerCase().startsWith('generate image') || prompt.toLowerCase().startsWith('create image')) {
    imageModeNext = false;
    inp.placeholder = 'Ask Collaper AI anything...';
    appendMsg('ai', '🎨 Generating image...');
    const res = await fetch('/api/image', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({prompt})
    });
    const data = await res.json();
    document.getElementById('chat-box').lastChild.remove();
    if (data.image_url) {
      appendMsg('ai', 'Here is your generated image:', data.image_url);
    } else {
      appendMsg('ai', '⚠️ ' + (data.error || 'Image generation failed.'));
    }
    return;
  }

  appendMsg('ai', 'Thinking...');
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      prompt,
      mode: currentMode,
      incognito: incognitoMode,
      chat_id: currentChatId
    })
  });
  const data = await res.json();
  document.getElementById('chat-box').lastChild.remove();
  if (data.chat_id) currentChatId = data.chat_id;
  appendMsg('ai', data.reply || 'No response.');
  if (!incognitoMode) loadHistoryList();
}

function quickPrompt(prefix) {
  const inp = document.getElementById('prompt-input');
  inp.value = prefix;
  inp.focus();
}

// --- MODE ACTIONS ---
async function checkLiveStock() {
  const sym = document.getElementById('stock-symbol').value.trim() || 'AAPL';
  const resBox = document.getElementById('stock-result');
  resBox.textContent = 'Fetching live quote for ' + sym + '...';
  const res = await fetch('/api/stock', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({symbol: sym})
  });
  const out = await res.json();
  if (out.data && out.data.ok) {
    const d = out.data;
    resBox.textContent = `${d.symbol} (${d.exchange}): ${d.price} ${d.currency} (${d.change >= 0 ? '+' : ''}${d.change} / ${d.pct}%)`;
  } else {
    resBox.textContent = typeof out.data === 'string' ? out.data : 'Ticker not found. Try AAPL, NVDA, or RELIANCE.NS.';
  }
}

function askStockAdvice() {
  const sym = document.getElementById('stock-symbol').value.trim();
  const q = sym
    ? `Analyze ${sym} stock: is it currently growing, what are the key risks, and should investors consider buying, holding, or selling?`
    : `Which stocks are showing strong growth right now, and what factors determine whether to buy or sell them?`;
  sendMessage(q);
}

function searchMap() {
  const q = encodeURIComponent(document.getElementById('map-query').value.trim() || 'Ankleshwar');
  document.getElementById('map-frame').src = `https://www.openstreetmap.org/export/embed.html?bbox=72.90%2C21.55%2C73.10%2C21.70&layer=mapnik`;
  sendMessage(`Give detailed route directions, nearby landmarks, and travel distance for: ${decodeURIComponent(q)}`);
}

function saveOfflineMap() {
  const place = document.getElementById('map-query').value.trim();
  if (!place) return alert('Enter a place or route name first.');
  const saved = JSON.parse(localStorage.getItem('collaper_offline_maps') || '[]');
  saved.push({place, date: new Date().toLocaleDateString()});
  localStorage.setItem('collaper_offline_maps', JSON.stringify(saved));
  renderOfflineMaps();
}

function renderOfflineMaps() {
  const saved = JSON.parse(localStorage.getItem('collaper_offline_maps') || '[]');
  const box = document.getElementById('offline-maps-box');
  box.innerHTML = saved.length
    ? '<b>Saved Offline Places:</b> ' + saved.map(s => `${s.place} (${s.date})`).join(' • ')
    : 'No offline places saved yet.';
}

function generateStudyNotes() {
  const cls = document.getElementById('edu-class').value;
  const sub = document.getElementById('edu-subject').value;
  const top = document.getElementById('edu-topic').value.trim() || 'Important Chapters';
  sendMessage(`Create structured ${cls} ${sub} study notes, key formulas/definitions, and practice questions on: ${top}`);
}

function searchEduVideos() {
  const cls = document.getElementById('edu-class').value;
  const sub = document.getElementById('edu-subject').value;
  const top = document.getElementById('edu-topic').value.trim() || 'Full Chapter';
  window.open(`https://www.youtube.com/results?search_query=${encodeURIComponent(cls + ' ' + sub + ' ' + top)}`, '_blank');
}

async function buildDocument() {
  const type = document.getElementById('doc-type').value;
  const title = document.getElementById('doc-title').value.trim() || 'Collaper_Notes';
  const content = document.getElementById('doc-content').value.trim();
  const status = document.getElementById('doc-status');
  status.textContent = 'Building ' + type.toUpperCase() + ' file...';
  const res = await fetch('/api/doc', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({type, title, content})
  });
  const data = await res.json();
  if (data.file) {
    status.innerHTML = `✅ Created! <a href="/docs/${data.file}" download="${data.file}">Click here to download ${data.file}</a>`;
  } else {
    status.textContent = '⚠️ ' + (data.error || 'Could not create file.');
  }
}

// --- HISTORY MANAGEMENT ---
async function loadHistoryList() {
  const res = await fetch('/api/history');
  const data = await res.json();
  const list = document.getElementById('history-list');
  list.innerHTML = '';
  (data.history || []).forEach(chat => {
    const item = document.createElement('div');
    item.className = 'hist-item';
    const title = document.createElement('span');
    title.className = 'hist-title';
    title.textContent = chat.title || 'Untitled Chat';
    title.onclick = () => openChat(chat);

    const del = document.createElement('button');
    del.className = 'hist-del';
    del.textContent = '✕';
    del.title = 'Delete this chat';
    del.onclick = async (e) => {
      e.stopPropagation();
      await fetch('/api/history/delete', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({chat_id: chat.id})
      });
      if (currentChatId === chat.id) newChat();
      loadHistoryList();
    };
    item.appendChild(title);
    item.appendChild(del);
    list.appendChild(item);
  });
}

function openChat(chat) {
  currentChatId = chat.id;
  document.getElementById('welcome-view').style.display = 'none';
  const box = document.getElementById('chat-box');
  box.innerHTML = '';
  (chat.messages || []).forEach(m => appendMsg(m.role, m.text));
}

function newChat() {
  currentChatId = null;
  document.getElementById('chat-box').innerHTML = '';
  document.getElementById('welcome-view').style.display = 'block';
}

async function clearAllHistory() {
  if (!confirm('Delete ALL saved chat history?')) return;
  await fetch('/api/history/clear', {method: 'POST'});
  newChat();
  loadHistoryList();
}

loadHistoryList();
</script>
</body>
</html>"""
