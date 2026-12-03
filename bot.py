import asyncio
import sqlite3
import re
import time
import json
import os
import io
import uuid
import base64
import threading
import urllib.parse
import urllib.request
import html
import urllib.error
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime
try:
    import qrcode
except ImportError:
    qrcode = None
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.types import (
    MessageEntityCustomEmoji,
    MessageEntityBold,
    MessageEntityItalic,
    MessageEntityCode,
    MessageEntityPre,
    MessageEntityTextUrl,
    MessageEntityStrike,
    MessageEntityUnderline,
    MessageEntitySpoiler,
    MessageEntityBlockquote,
    InputUser,
    InputPeerUser,
    InputUserEmpty,
    UserStatusRecently,
    UserStatusOnline,
    UserStatusLastWeek,
)
from telethon.errors import (
    SessionPasswordNeededError,
    FloodWaitError,
    PhoneCodeInvalidError,
    PasswordHashInvalidError,
)
from telethon.tl.functions.messages import (
    GetChatInviteImportersRequest,
    HideChatJoinRequestRequest,
)

# ================= CONFIGURATION =================
# Client: Set these via environment variables OR directly replace the default values below.
API_ID = int(os.getenv("API_ID", "16136179") or 0)
API_HASH = os.getenv("API_HASH", "034829a2c70c64e1f5c442274c77e479")
BOT_TOKEN = os.getenv("BOT_TOKEN", "9102462108:AAEJ_j7XeU9D6bhFYzsI23dHBOfF2wYDb24")

ADMIN_IDS = [
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "8601101339").split(",") if x.strip().isdigit()
]  # Or add numeric IDs directly, e.g. [123456789], or run /claimadmin after start
OWNER_USERNAME = os.getenv("OWNER_USERNAME", "@YourSupportUsername")
UPI_ID = os.getenv("UPI_ID", "yourname@upi")
UPI_NAME = os.getenv("UPI_NAME", "Your Name")
WEB_APP_URL = os.getenv("WEB_APP_URL", "")
MINI_APP_HOST = "127.0.0.1"
MINI_APP_PORT = 8765

JR_SEND_DELAY = 0.0001          # ~10000/sec (admin can change via settings)
FREE_JR_LIMIT = 500             # Free users JR DM limit (admin can change). Premium users get much higher.
REFERRAL_VIP_DAYS = 1.0         # +1 Din (24 Hours) Free VIP Access per referral

MAX_ACCOUNTS = 5
REFERRAL_BONUS_INR = 10.0
DM_COOLDOWN = 45
GC_COOLDOWN = 30
ONLINE_SKIP_DM = True

PREMIUM_PLANS = {
    "3d":  {"days": 3,  "price": 10, "title": "3 Days Premium"},
    "7d":  {"days": 7,  "price": 20, "title": "7 Days Premium"},
    "15d": {"days": 15, "price": 35, "title": "15 Days Premium"},
    "30d": {"days": 30, "price": 60, "title": "30 Days Premium"},
}

MINI_APP_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>ELITE PRO LAUNCH APP</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: #f4f5f7;
      --card: #ffffff;
      --surface: #f1f3f6;
      --text: #111827;
      --muted: #6b7280;
      --accent: #e11d48;
      --accent-soft: #ffe4e6;
      --purple: #7c3aed;
      --green: #16a34a;
      --blue: #2563eb;
      --border: #e5e7eb;
    }
    body.dark {
      --bg: #0b0f19;
      --card: #131926;
      --surface: #1c2436;
      --text: #f3f4f6;
      --muted: #9ca3af;
      --accent: #f43f5e;
      --accent-soft: rgba(244,63,94,0.16);
      --border: #263045;
    }
    * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; -webkit-tap-highlight-color: transparent; }
    body { margin: 0; padding: 12px 12px 84px 12px; background: var(--bg); color: var(--text); transition: 0.2s; }
    .header-card {
      background: var(--card); border-radius: 16px; padding: 12px 14px;
      border: 1px solid var(--border); margin-bottom: 12px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.03);
    }
    .top-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
    .brand { display: flex; align-items: center; gap: 10px; }
    .bolt-icon {
      width: 40px; height: 40px; border-radius: 12px;
      background: linear-gradient(135deg, #111827, #31102f);
      color: #fff; display: flex; align-items: center; justify-content: center;
      font-size: 20px; font-weight: 900; position: relative;
    }
    .online-dot {
      width: 10px; height: 10px; border-radius: 50%; background: #22c55e;
      border: 2px solid var(--card); position: absolute; bottom: -1px; right: -1px;
    }
    .brand-title { font-size: 16px; font-weight: 800; display: flex; align-items: center; gap: 6px; }
    .pro-badge {
      font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 6px;
      background: var(--surface); border: 1px solid var(--border); color: var(--text);
    }
    .sub-id { font-size: 11.5px; color: var(--muted); font-weight: 700; margin-top: 2px; }
    .icon-btns { display: flex; gap: 8px; }
    .circle-btn {
      width: 36px; height: 36px; border-radius: 50%; border: 1px solid var(--border);
      background: var(--surface); color: var(--text); font-size: 16px; cursor: pointer;
      display: flex; align-items: center; justify-content: center;
    }
    .acc-row { display: flex; gap: 8px; margin-top: 12px; }
    select, input[type="text"], input[type="number"], textarea {
      width: 100%; border: 1px solid var(--border); background: var(--surface);
      color: var(--text); border-radius: 12px; padding: 11px 12px;
      font-size: 13.5px; font-weight: 600; outline: none;
    }
    .scan-btn {
      white-space: nowrap; border: 1px solid #fecdd3; background: var(--accent-soft);
      color: var(--accent); border-radius: 12px; padding: 0 14px;
      font-size: 13px; font-weight: 800; cursor: pointer;
    }
    .section { display: none; }
    .section.active { display: block; }
    .card {
      background: var(--card); border-radius: 16px; padding: 14px;
      border: 1px solid var(--border); margin-bottom: 12px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.03);
    }
    .card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .card-title { font-size: 14.5px; font-weight: 800; }
    .hint-red { font-size: 11.5px; font-weight: 700; color: var(--accent); }
    .toolbar-box {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 14px; padding: 8px; margin-bottom: 10px;
    }
    .fmt-row { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 8px; }
    .fmt-btn {
      width: 34px; height: 32px; border-radius: 8px; border: 1px solid var(--border);
      background: var(--card); color: var(--text); font-weight: 800; font-size: 13px; cursor: pointer;
    }
    .font-select { background: var(--card); padding: 8px 10px; font-size: 12.5px; }
    textarea { min-height: 105px; resize: vertical; line-height: 1.45; }
    .chips { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 10px; }
    .chip {
      border: 1px solid var(--border); background: var(--surface); color: var(--text);
      padding: 6px 10px; border-radius: 9px; font-size: 12px; font-weight: 700; cursor: pointer;
    }
    .divider { height: 1px; background: var(--border); margin: 14px 0; }
    .media-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .media-title { font-size: 13.5px; font-weight: 800; }
    .media-sub { font-size: 11.5px; font-weight: 700; color: var(--muted); }
    .gallery-btn {
      width: 100%; border: none; border-radius: 12px; padding: 13px;
      background: linear-gradient(90deg, #7c3aed, #6d28d9);
      color: #fff; font-size: 14px; font-weight: 800; cursor: pointer; margin-bottom: 8px;
    }
    .helper { font-size: 11.5px; color: var(--muted); font-weight: 600; margin-top: 6px; line-height: 1.4; }
    .btn-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 12px; }
    .btn-primary {
      width: 100%; border: none; border-radius: 12px; padding: 13px;
      font-size: 14px; font-weight: 800; color: #fff; cursor: pointer;
    }
    .bg-red { background: #e11d48; }
    .bg-green { background: #16a34a; }
    .bg-blue { background: #2563eb; }
    .stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .stat-box { background: var(--surface); padding: 12px; border-radius: 12px; border: 1px solid var(--border); }
    .stat-lbl { font-size: 11.5px; color: var(--muted); font-weight: 700; }
    .stat-val { font-size: 16px; font-weight: 800; margin-top: 4px; }
    .bottom-nav {
      position: fixed; bottom: 0; left: 0; right: 0;
      background: var(--card); border-top: 1px solid var(--border);
      display: grid; grid-template-columns: repeat(6, 1fr);
      padding: 6px 4px; z-index: 50;
    }
    .nav-item {
      border: none; background: transparent; color: var(--muted);
      display: flex; flex-direction: column; align-items: center; gap: 3px;
      font-size: 10.5px; font-weight: 700; cursor: pointer; padding: 4px 0;
    }
    .nav-item.active { color: var(--accent); }
    .nav-ico { font-size: 17px; }
    .toast {
      position: fixed; top: 14px; left: 50%; transform: translateX(-50%);
      background: #111827; color: #fff; padding: 9px 16px; border-radius: 999px;
      font-size: 12.5px; font-weight: 700; display: none; z-index: 99;
    }
  </style>
</head>
<body>
  <div id="toast" class="toast">Saved!</div>

  <div class="header-card">
    <div class="top-row">
      <div class="brand">
        <div class="bolt-icon">⚡<span class="online-dot"></span></div>
        <div>
          <div class="brand-title"><span id="brandName">LAUNCH APP</span> <span class="pro-badge">ELITE PRO</span></div>
          <div class="sub-id" id="userMeta">USER • ACTIVE</div>
        </div>
      </div>
      <div class="icon-btns">
        <button class="circle-btn" onclick="toggleTheme()" title="Theme">🌙</button>
        <button class="circle-btn" onclick="loadState()" title="Refresh">🔄</button>
      </div>
    </div>
    <div class="acc-row">
      <select id="accountSelect">
        <option value="all">-- Choose Account (All Hosted) --</option>
      </select>
      <button class="scan-btn" onclick="scanAccounts()">🔍 Scan</button>
    </div>
  </div>

  <!-- TAB 1: OVERVIEW -->
  <div id="tab-overview" class="section">
    <div class="card">
      <div class="card-head">
        <span class="card-title">Account Overview</span>
        <span class="hint-red" id="premBadge">VIP ACTIVE</span>
      </div>
      <div class="stat-grid">
        <div class="stat-box"><div class="stat-lbl">Wallet Balance</div><div class="stat-val" id="statBal">₹0.00</div></div>
        <div class="stat-box"><div class="stat-lbl">Hosted Accounts</div><div class="stat-val" id="statAcc">0 / 5</div></div>
        <div class="stat-box"><div class="stat-lbl">JR Limit</div><div class="stat-val" id="statJr">500</div></div>
        <div class="stat-box"><div class="stat-lbl">Referrals</div><div class="stat-val" id="statRef">0 Users</div></div>
      </div>
      <div class="btn-row">
        <button class="btn-primary bg-green" onclick="apiAction('start_ads')">Start Ads</button>
        <button class="btn-primary bg-red" onclick="apiAction('stop_ads')">Stop Ads</button>
      </div>
    </div>
  </div>

  <!-- TAB 2: PHONES -->
  <div id="tab-phones" class="section">
    <div class="card">
      <div class="card-head">
        <span class="card-title">Hosted Telegram Accounts</span>
        <span class="hint-red">Max 5 Accounts</span>
      </div>
      <div id="accListBox" class="helper">Tap Scan to load hosted phone numbers.</div>
      <div style="margin-top:12px;">
        <button class="btn-primary bg-blue" onclick="sendToBot({action:'add_acc'})">+ Add New Session / Phone</button>
      </div>
    </div>
  </div>

  <!-- TAB 3: BULK DMS -->
  <div id="tab-bulk" class="section active">
    <div class="card">
      <div class="card-head">
        <span class="card-title">Broadcast Message</span>
        <span class="hint-red">Supports HTML &amp; Custom Emojis</span>
      </div>

      <div class="toolbar-box">
        <div class="fmt-row">
          <button class="fmt-btn" onclick="wrapTag('b')"><b>B</b></button>
          <button class="fmt-btn" onclick="wrapTag('i')"><i>I</i></button>
          <button class="fmt-btn" onclick="wrapTag('u')"><u>U</u></button>
          <button class="fmt-btn" onclick="wrapTag('s')"><s>S</s></button>
          <button class="fmt-btn" onclick="wrapTag('code')">&lt;/&gt;</button>
          <button class="fmt-btn" onclick="wrapTag('blockquote')">❝</button>
          <button class="fmt-btn" onclick="wrapTag('tg-spoiler')">👁</button>
        </div>
        <select id="fontStyleSelect" class="font-select" onchange="applyFancyFont()">
          <option value="normal">🔤 14+ Fancy Fonts...</option>
          <option value="bold">𝐁𝐨𝐥𝐝 𝐒𝐞𝐫𝐢𝐟</option>
          <option value="sans_bold">𝗕𝗼𝗹𝗱 𝗦𝗮𝗻𝘀</option>
          <option value="italic">𝘉𝘰𝘭𝘥 𝘐𝘵𝘢𝘭𝘪𝘤</option>
          <option value="mono">𝙼𝚘𝚗𝚘𝚜𝚙𝚊𝚌𝚎</option>
          <option value="script">𝓑𝓸𝓵𝓭 𝓢𝓬𝓻𝓲𝓹𝓽</option>
        </select>
      </div>

      <textarea id="msgInput" placeholder="Hello {first_name}! Special offer for you..."></textarea>

      <div class="chips">
        <button class="chip" onclick="insertVar('{first_name}')">{first_name}</button>
        <button class="chip" onclick="insertVar('{last_name}')">{last_name}</button>
        <button class="chip" onclick="insertVar('{username}')">{username}</button>
        <button class="chip" onclick="insertVar('{user_id}')">{user_id}</button>
      </div>

      <div class="divider"></div>

      <div class="media-head">
        <span class="media-title">🖼 Photo / Media Attachment (Optional)</span>
        <span class="media-sub">1 to Multiple Photos</span>
      </div>

      <input type="file" id="galleryPicker" accept="image/*" multiple style="display:none" onchange="handleGallerySelect(event)" />
      <button class="gallery-btn" onclick="document.getElementById('galleryPicker').click()">☁️ 📁 Upload Photos from Gallery</button>
      <input type="text" id="mediaUrlInput" placeholder="Photo URL, File ID, ya upar Gallery se upload karein" />
      <div class="helper">Gallery se choose karein ya direct URL/File ID dalein (comma-separated for Album).</div>

      <div class="btn-row">
        <input type="number" id="dmLimitInput" value="500" min="1" max="10000" placeholder="DMs Limit (500)" />
        <button class="btn-primary bg-green" onclick="startBulkDMs()">🚀 Start Bulk DMs</button>
      </div>
    </div>
  </div>

  <!-- TAB 4: ADS BOT -->
  <div id="tab-ads" class="section">
    <div class="card">
      <div class="card-head">
        <span class="card-title">Group Auto-Ads Control</span>
        <span class="hint-red">24/7 Loop</span>
      </div>
      <textarea id="adMsgInput" placeholder="Enter group advertisement message..."></textarea>
      <div class="btn-row">
        <button class="btn-primary bg-blue" onclick="saveAdMsg()">Save Ad Message</button>
        <button class="btn-primary bg-green" onclick="apiAction('start_ads')">Start Group Ads</button>
      </div>
    </div>
  </div>

  <!-- TAB 5: REQ DMS (500 LIMIT + ACCEPT) -->
  <div id="tab-req" class="section">
    <div class="card">
      <div class="card-head">
        <span class="card-title">Join Request DM &amp; Accept</span>
        <span class="hint-red">Free Limit: 500 | VIP: 10000+</span>
      </div>
      <input type="text" id="jrChannelInput" placeholder="@ChannelUsername ya https://t.me/+InviteLink" style="margin-bottom:8px;" />
      <input type="number" id="jrLimitInput" value="500" min="1" max="10000" style="margin-bottom:8px;" />
      <textarea id="jrMsgInput" placeholder="Join request user ko bhejne wala DM message..."></textarea>
      <div class="btn-row">
        <button class="btn-primary bg-blue" onclick="startJrCampaign()">Send JR DMs</button>
        <button class="btn-primary bg-green" onclick="acceptJrRequests()">Accept Requests</button>
      </div>
    </div>
  </div>

  <!-- TAB 6: VIP PLAN + WORKING UPI QR -->
  <div id="tab-vip" class="section">
    <div class="card">
      <div class="card-head">
        <span class="card-title">VIP Plans &amp; Instant UPI QR</span>
        <span class="hint-red">Auto QR Generator</span>
      </div>
      <div class="btn-row">
        <button class="btn-primary bg-green" onclick="requestQr('3d', 10)">3 Days — ₹10 QR</button>
        <button class="btn-primary bg-blue" onclick="requestQr('7d', 20)">7 Days — ₹20 QR</button>
        <button class="btn-primary bg-blue" onclick="requestQr('15d', 35)">15 Days — ₹35 QR</button>
        <button class="btn-primary bg-green" onclick="requestQr('30d', 60)">30 Days — ₹60 QR</button>
      </div>
      <div id="qrPreviewBox" style="text-align:center;margin-top:14px;"></div>
    </div>
  </div>

  <nav class="bottom-nav">
    <button class="nav-item" onclick="switchTab('overview', this)"><span class="nav-ico">⊞</span>Overview</button>
    <button class="nav-item" onclick="switchTab('phones', this)"><span class="nav-ico">📱</span>Phones</button>
    <button class="nav-item active" onclick="switchTab('bulk', this)"><span class="nav-ico">✈️</span>Bulk DMs</button>
    <button class="nav-item" onclick="switchTab('ads', this)"><span class="nav-ico">📢</span>Ads Bot</button>
    <button class="nav-item" onclick="switchTab('req', this)"><span class="nav-ico">📡</span>Req DMs</button>
    <button class="nav-item" onclick="switchTab('vip', this)"><span class="nav-ico">👑</span>VIP Plan</button>
  </nav>

  <script>
    const tg = window.Telegram && window.Telegram.WebApp;
    let currentUserId = 0;
    let uploadedPhotosBase64 = [];

    if (tg) {
      tg.ready();
      tg.expand();
      const u = tg.initDataUnsafe && tg.initDataUnsafe.user;
      if (u && u.id) {
        currentUserId = u.id;
        const uname = (u.username || u.first_name || "USER").toUpperCase();
        document.getElementById("userMeta").textContent = `${uname} • ACTIVE (${u.id})`;
      }
    }

    function showToast(msg) {
      const t = document.getElementById("toast");
      t.textContent = msg;
      t.style.display = "block";
      setTimeout(() => { t.style.display = "none"; }, 2200);
    }

    function toggleTheme() {
      document.body.classList.toggle("dark");
    }

    function switchTab(tab, el) {
      document.querySelectorAll(".section").forEach(s => s.classList.remove("active"));
      document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
      document.getElementById("tab-" + tab).classList.add("active");
      el.classList.add("active");
    }

    function wrapTag(tag) {
      const ta = document.getElementById("msgInput");
      const start = ta.selectionStart, end = ta.selectionEnd;
      const sel = ta.value.substring(start, end) || "text";
      ta.value = ta.value.substring(0, start) + `<${tag}>${sel}</${tag}>` + ta.value.substring(end);
      ta.focus();
    }

    function insertVar(token) {
      const ta = document.getElementById("msgInput");
      const pos = ta.selectionStart || ta.value.length;
      ta.value = ta.value.substring(0, pos) + token + ta.value.substring(pos);
      ta.focus();
    }

    function mapUnicode(str, upperStart, lowerStart) {
      return [...str].map(ch => {
        const c = ch.charCodeAt(0);
        if (c >= 65 && c <= 90) return String.fromCodePoint(upperStart + (c - 65));
        if (c >= 97 && c <= 122) return String.fromCodePoint(lowerStart + (c - 97));
        return ch;
      }).join("");
    }

    function applyFancyFont() {
      const mode = document.getElementById("fontStyleSelect").value;
      const ta = document.getElementById("msgInput");
      if (!ta.value || mode === "normal") return;
      const ranges = {
        bold: [0x1D400, 0x1D41A],
        sans_bold: [0x1D5D4, 0x1D5EE],
        italic: [0x1D63C, 0x1D656],
        mono: [0x1D670, 0x1D68A],
        script: [0x1D4D0, 0x1D4EA],
      };
      if (ranges[mode]) {
        ta.value = mapUnicode(ta.value, ranges[mode][0], ranges[mode][1]);
        showToast("Font Applied!");
      }
    }

    function handleGallerySelect(e) {
      const files = Array.from(e.target.files || []);
      uploadedPhotosBase64 = [];
      const names = [];
      files.slice(0, 5).forEach(file => {
        names.push(file.name);
        const reader = new FileReader();
        reader.onload = ev => { uploadedPhotosBase64.push(ev.target.result); };
        reader.readAsDataURL(file);
      });
      document.getElementById("mediaUrlInput").value = names.join(", ");
      showToast(`${files.length} photo(s) selected`);
    }

    function sendToBot(payload) {
      payload.user_id = currentUserId;
      if (tg && tg.sendData) {
        try { tg.sendData(JSON.stringify(payload)); } catch (e) {}
      }
    }

    async function postApi(endpoint, body) {
      body.user_id = currentUserId;
      try {
        const res = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body)
        });
        return await res.json();
      } catch (e) {
        sendToBot(body);
        return { ok: true, via_bot: true };
      }
    }

    async function loadState() {
      try {
        const res = await fetch(`/api/state?user_id=${currentUserId}`);
        const d = await res.json();
        if (d.ok) {
          document.getElementById("statBal").textContent = "₹" + Number(d.balance || 0).toFixed(2);
          document.getElementById("statAcc").textContent = `${(d.accounts || []).length} / 5`;
          document.getElementById("statJr").textContent = d.jr_limit || 500;
          document.getElementById("statRef").textContent = `${d.referrals || 0} Users`;
          const sel = document.getElementById("accountSelect");
          sel.innerHTML = `<option value="all">-- Choose Account (${(d.accounts || []).length} Active) --</option>`;
          (d.accounts || []).forEach(a => {
            const opt = document.createElement("option");
            opt.value = a.id;
            opt.textContent = a.phone;
            sel.appendChild(opt);
          });
          document.getElementById("accListBox").innerHTML = (d.accounts || []).length
            ? d.accounts.map(a => `• <b>${a.phone}</b> (Online 🟢)`).join("<br>")
            : "Koi account hosted nahi hai.";
        }
      } catch (e) {}
    }

    function scanAccounts() {
      loadState();
      showToast("Accounts Scanned!");
    }

    async function apiAction(action) {
      await postApi("/api/action", { action });
      showToast("Command Sent: " + action);
    }

    async function startBulkDMs() {
      const msg = document.getElementById("msgInput").value.trim();
      const media = document.getElementById("mediaUrlInput").value.trim();
      const limit = parseInt(document.getElementById("dmLimitInput").value || "500", 10);
      if (!msg) return showToast("Pehle message likhein!");
      await postApi("/api/action", {
        action: "bulk_dms",
        message: msg,
        media_url: media,
        photos: uploadedPhotosBase64,
        limit: limit
      });
      showToast(`Bulk DMs Started (Limit: ${limit})!`);
    }

    async function saveAdMsg() {
      const msg = document.getElementById("adMsgInput").value.trim();
      if (!msg) return showToast("Ad message enter karein!");
      await postApi("/api/action", { action: "set_ad", message: msg });
      showToast("Ad Message Saved!");
    }

    async function startJrCampaign() {
      const ch = document.getElementById("jrChannelInput").value.trim();
      const lim = parseInt(document.getElementById("jrLimitInput").value || "500", 10);
      const msg = document.getElementById("jrMsgInput").value.trim();
      if (!ch || !msg) return showToast("Channel aur JR message dono dalein!");
      await postApi("/api/action", { action: "jr_campaign", channel: ch, limit: lim, message: msg });
      showToast(`JR DMs Started (Limit ${lim})!`);
    }

    async function acceptJrRequests() {
      const ch = document.getElementById("jrChannelInput").value.trim();
      const lim = parseInt(document.getElementById("jrLimitInput").value || "500", 10);
      if (!ch) return showToast("Channel link/username dalein!");
      await postApi("/api/action", { action: "jr_accept", channel: ch, limit: lim });
      showToast(`Accepting ${lim} Requests...`);
    }

    async function requestQr(plan, amount) {
      const box = document.getElementById("qrPreviewBox");
      box.innerHTML = `<img src="/api/qr?amount=${amount}&plan=${plan}&user_id=${currentUserId}" style="width:200px;height:200px;border-radius:12px;border:1px solid var(--border);" /><div class="helper">Scan &amp; Pay ₹${amount} via UPI</div>`;
      await postApi("/api/action", { action: "send_qr", plan: plan, amount: amount });
      showToast(`₹${amount} UPI QR Generated!`);
    }

    loadState();
  </script>
</body>
</html>"""

_raw_bot_id = str(BOT_TOKEN).split(":")[0].strip()
_BOT_ID = _raw_bot_id if _raw_bot_id.isdigit() else "default"
MEDIA_DIR = f"ad_media_{_BOT_ID}"
os.makedirs(MEDIA_DIR, exist_ok=True)
_BOT_SESSION = f"bot_session_{_BOT_ID}"
bot = TelegramClient(_BOT_SESSION, API_ID or 1, API_HASH or "placeholder")
BOT_USERNAME = ""


def _http_post_json_sync(url: str, payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        raw = he.read().decode("utf-8", errors="ignore")
        try:
            return json.loads(raw)
        except Exception:
            return {"ok": False, "error_code": he.code, "description": raw or str(he)}


def _http_post_multipart_sync(url: str, fields: dict, file_field: str, filename: str, content_type: str, file_bytes: bytes) -> dict:
    boundary = f"----PyBotBoundary{uuid.uuid4().hex}"
    crlf = "\r\n"
    parts = []

    for k, v in fields.items():
        parts.append(f"--{boundary}{crlf}".encode("utf-8"))
        parts.append(f'Content-Disposition: form-data; name="{k}"{crlf}{crlf}'.encode("utf-8"))
        parts.append(str(v).encode("utf-8"))
        parts.append(crlf.encode("utf-8"))

    parts.append(f"--{boundary}{crlf}".encode("utf-8"))
    parts.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"{crlf}'.encode("utf-8")
    )
    parts.append(f"Content-Type: {content_type}{crlf}{crlf}".encode("utf-8"))
    parts.append(file_bytes)
    parts.append(crlf.encode("utf-8"))
    parts.append(f"--{boundary}--{crlf}".encode("utf-8"))

    body = b"".join(parts)
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        raw = he.read().decode("utf-8", errors="ignore")
        try:
            return json.loads(raw)
        except Exception:
            return {"ok": False, "error_code": he.code, "description": raw or str(he)}


SMALL_CAPS_MAP = {
    "A": "ᴀ", "B": "ʙ", "C": "ᴄ", "D": "ᴅ", "E": "ᴇ", "F": "ꜰ", "G": "ɢ",
    "H": "ʜ", "I": "ɪ", "J": "ᴊ", "K": "ᴋ", "L": "ʟ", "M": "ᴍ", "N": "ɴ",
    "O": "ᴏ", "P": "ᴘ", "Q": "ǫ", "R": "ʀ", "S": "ꜱ", "T": "ᴛ", "U": "ᴜ",
    "V": "ᴠ", "W": "ᴡ", "X": "x", "Y": "ʏ", "Z": "ᴢ",
}

def to_small_caps(text: str, title_first_big: bool = True) -> str:
    out = []
    at_word_start = True
    for ch in str(text):
        if ch.isalpha():
            up = ch.upper()
            if title_first_big and at_word_start:
                out.append(up)
            else:
                out.append(SMALL_CAPS_MAP.get(up, ch))
            at_word_start = False
        else:
            out.append(ch)
            at_word_start = True
    return "".join(out)

def b_text(text: str, icon_emoji_id: str = "") -> str:
    return to_small_caps(text, title_first_big=True)


def clean_no_star(text: str) -> str:
    return str(text or "").replace("*", "")


def p_font(text: str) -> str:
    out = []
    for ch in str(text):
        if "A" <= ch <= "Z":
            out.append(chr(0x1D468 + ord(ch) - ord("A")))
        elif "a" <= ch <= "z":
            out.append(chr(0x1D482 + ord(ch) - ord("a")))
        else:
            out.append(ch)
    return "".join(out)


def pe(eid, fallback):
    return f'<tg-emoji emoji-id="{eid}">{fallback}</tg-emoji>'


E_ROCKET = pe("5445284980978621387", "🚀")
E_CROWN = pe("5368324170671202286", "👑")
E_STAR = pe("5328150786046175119", "⚡")
E_DIAM = pe("5427009714745517609", "👑")
E_CHECK = pe("5206607081334906820", "✅")
E_CROSS = pe("5210952531676504517", "❌")
E_FIRE = pe("5424972470023104089", "⚡")
E_BELL = pe("5454182070156794055", "🔔")
E_GEAR = pe("5341715473882955310", "⚙️")
E_CHAT = pe("5465300082628763143", "💬")
E_CART = pe("5397782960512444700", "🛒")
E_ROBOT = pe("5373012449597335010", "🤖")
E_LOCK = pe("5312385352116663474", "🔒")
E_SHIELD = pe("5373098009640836781", "🛡")
E_SPARK = pe("5447410659077661506", "✨")
E_WARN = pe("5447644880824181073", "🔔")
E_USER = pe("5373097803499402835", "👤")
E_ADMIN = pe("5368324170671202286", "👑")
E_GIFT = pe("5397782960512444700", "🎁")
E_COIN = pe("5427009714745517609", "💰")


def c_btn(text, callback_data=None, url=None, style="blue", icon_emoji_id="5447410659077661506"):
    """Create inline button with Telegram Bot API 9.4+ style colors + premium custom emoji icon.
    style: blue/primary, green/success, red/danger
    Always applies a style + premium icon so every button is colored and has emoji.
    """
    b = {"text": str(text)}
    if callback_data:
        b["callback_data"] = str(callback_data)[:64]
    if url:
        b["url"] = str(url)

    # Always set a premium custom emoji icon
    if icon_emoji_id:
        b["icon_custom_emoji_id"] = str(icon_emoji_id)
    else:
        b["icon_custom_emoji_id"] = "5447410659077661506"  # spark default

    # Map friendly names → official API values (Bot API 9.4+)
    style_map = {
        "blue": "primary",
        "primary": "primary",
        "green": "success",
        "success": "success",
        "red": "danger",
        "danger": "danger",
    }
    mapped = style_map.get(str(style).lower().strip() if style else "", None)

    # Smart fallback by button text if style missing/invalid
    if not mapped:
        t = str(text).lower()
        if any(k in t for k in ("cancel", "stop", "remove", "delete", "back", "reject", "no", "close")):
            mapped = "danger"
        elif any(k in t for k in ("start", "accept", "submit", "confirm", "yes", "approve", "pay", "buy", "save", "go")):
            mapped = "success"
        else:
            mapped = "primary"

    b["style"] = mapped
    return b


def sanitize_buttons(buttons):
    if not buttons:
        return None
    out = []
    for row in buttons:
        new_row = []
        for b in row:
            nb = {
                k: v
                for k, v in b.items()
                if k in ("text", "callback_data", "url", "icon_custom_emoji_id", "web_app", "login_url", "style")
            }
            if "text" in nb:
                new_row.append(nb)
        if new_row:
            out.append(new_row)
    return out


def strip_button_icons(buttons):
    if not buttons:
        return None
    out = []
    for row in buttons:
        new_row = []
        for b in row:
            nb = {k: v for k, v in b.items() if k != "icon_custom_emoji_id"}
            new_row.append(nb)
        if new_row:
            out.append(new_row)
    return out


def strip_button_extras(buttons):
    if not buttons:
        return None
    out = []
    for row in buttons:
        new_row = []
        for b in row:
            nb = {k: v for k, v in b.items() if k not in ("icon_custom_emoji_id", "style")}
            new_row.append(nb)
        if new_row:
            out.append(new_row)
    return out


def strip_tg_emoji_html(text):
    return re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", text or "")


async def bot_api(method, payload):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    try:
        data = await asyncio.to_thread(_http_post_json_sync, url, payload)
        if not data.get("ok"):
            print(f"[API] {method} FAIL:", data.get("description") or data)
        return data
    except Exception as e:
        print(f"[API] {method} EXCEPTION:", e)
        return {"ok": False, "description": str(e)}


def generate_upi_qr(amount: float, note: str = "Premium"):
    pa = urllib.parse.quote(str(get_upi_id()).strip(), safe="")
    pn = urllib.parse.quote(str(get_upi_name()).strip(), safe="")
    am = f"{float(amount):.2f}"
    tn = urllib.parse.quote(re.sub(r"[^A-Za-z0-9_-]", "", str(note))[:24] or "VIPPlan", safe="")
    upi_url = f"upi://pay?pa={pa}&pn={pn}&am={am}&cu=INR&tn={tn}"

    if qrcode is None:
        return upi_url.encode("utf-8"), "upi_qr.txt", "text/plain", upi_url

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(upi_url)
    qr.make(fit=True)

    try:
        img = qr.make_image(fill_color="black", back_color="white")
        bio = io.BytesIO()
        img.save(bio, format="PNG")
        bio.seek(0)
        return bio.getvalue(), "upi_qr.png", "image/png", upi_url
    except Exception:
        try:
            from qrcode.image.svg import SvgPathImage
            svg_img = qr.make_image(image_factory=SvgPathImage)
            bio = io.BytesIO()
            svg_img.save(bio)
            bio.seek(0)
            return bio.getvalue(), "upi_qr.svg", "image/svg+xml", upi_url
        except Exception:
            ascii_qr = []
            for row in qr.modules:
                ascii_qr.append("".join("##" if c else "  " for c in row))
            raw_txt = upi_url + "\n\n" + "\n".join(ascii_qr)
            return raw_txt.encode("utf-8"), "upi_qr.txt", "text/plain", upi_url


CAPTCHA_EMOJI_POOL = [
    ("🥳", "5447410659077661506"),
    ("❤️", "5206607081334906820"),
    ("🏆", "5368324170671202286"),
    ("💵", "5427009714745517609"),
    ("✅", "5206607081334906820"),
    ("🤡", "5210952531676504517"),
    ("🚀", "5445284980978621387"),
    ("⚡", "5328150786046175119"),
    ("🔥", "5424972470023104089"),
    ("💎", "5427009714745517609"),
    ("🎁", "5397782960512444700"),
    ("👑", "5368324170671202286"),
]


def _render_emoji_captcha_png(target_emoji: str) -> bytes:
    """Render clean white card with 'Find this emoji', target emoji, and 'Human Verification'."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        w, h = 760, 500
        img = Image.new("RGB", (w, h), "#ffffff")
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([12, 12, w - 12, h - 12], radius=24, fill="#ffffff", outline="#e5e7eb", width=4)

        font_paths = [
            "/system/fonts/NotoColorEmoji.ttf",
            "/system/fonts/AppleColorEmoji.ttc",
            "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        emoji_font = None
        for fp in font_paths:
            if os.path.exists(fp):
                try:
                    emoji_font = ImageFont.truetype(fp, 130)
                    break
                except Exception:
                    pass
        if emoji_font is None:
            emoji_font = ImageFont.load_default()

        title_font = None
        sub_font = None
        for fp in [
            "/system/fonts/Roboto-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]:
            if os.path.exists(fp):
                try:
                    title_font = ImageFont.truetype(fp, 44)
                    sub_font = ImageFont.truetype(fp, 28)
                    break
                except Exception:
                    pass
        if title_font is None:
            title_font = ImageFont.load_default()
        if sub_font is None:
            sub_font = ImageFont.load_default()

        title_str = "Find this emoji"
        tb = draw.textbbox((0, 0), title_str, font=title_font)
        draw.text(((w - (tb[2] - tb[0])) // 2, 46), title_str, fill="#111827", font=title_font)

        eb = draw.textbbox((0, 0), target_emoji, font=emoji_font)
        ew, eh = eb[2] - eb[0], eb[3] - eb[1]
        draw.text(((w - ew) // 2 - eb[0], 155), target_emoji, fill="#111827", font=emoji_font)

        sub_str = "Human Verification"
        sb = draw.textbbox((0, 0), sub_str, font=sub_font)
        draw.text(((w - (sb[2] - sb[0])) // 2, h - 78), sub_str, fill="#4b5563", font=sub_font)

        bio = io.BytesIO()
        img.save(bio, format="PNG")
        bio.seek(0)
        return bio.getvalue()
    except Exception:
        return b""


async def send_human_verification_captcha(chat_id, user_id, attempt_no=1, pending_ref=None):
    import random
    if pending_ref is None:
        pending_ref = (user_states.get(user_id) or {}).get("pending_ref")
    pool = list(CAPTCHA_EMOJI_POOL)
    target_emoji, target_icon = random.choice(pool)
    distractors = [x for x in pool if x[0] != target_emoji]
    random.shuffle(distractors)
    choices = distractors[:5] + [(target_emoji, target_icon)]
    random.shuffle(choices)

    user_states[user_id] = {
        "step": "wait_emoji_captcha",
        "target_emoji": target_emoji,
        "attempt_no": attempt_no,
        "pending_ref": pending_ref,
    }

    bot_name = get_bot_display_name()
    caption = (
        f"{E_CROWN} <b>{b_text('HUMAN VERIFICATION REQUIRED')}</b> {E_CHECK}\n\n"
        f"<blockquote>"
        f"{E_GEAR} <b>{b_text('To keep')} {b_text(bot_name)} {b_text('safe from automated and spam activity, please complete this quick verification.')}</b>\n\n"
        f"{E_FIRE} <b>{b_text('Tap the emoji shown in the image:')}</b>\n"
        f"{E_GIFT} <b>{b_text('Verification Challenge')} #{attempt_no}</b>\n\n"
        f"{E_SPARK} <b>{b_text('This verification is required once for your account.')}</b>"
        f"</blockquote>"
    )

    kb_rows = []
    for i in range(0, 6, 3):
        row = []
        for em, ic_id in choices[i:i + 3]:
            row.append(
                c_btn(
                    b_text(em, icon_emoji_id=ic_id),
                    callback_data=f"vcap_{em}",
                    style="green",
                    icon_emoji_id=ic_id,
                )
            )
        kb_rows.append(row)
    kb_rows.append([
        c_btn(
            b_text("Change Emoji", icon_emoji_id="5328150786046175119"),
            callback_data="vcap_refresh",
            style="blue",
            icon_emoji_id="5328150786046175119",
        )
    ])

    png_bytes = _render_emoji_captcha_png(target_emoji)
    if png_bytes:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
        for use_icons in (True, False):
            cur_kb = {"inline_keyboard": kb_rows if use_icons else strip_button_icons(kb_rows)}
            fields = {
                "chat_id": str(chat_id),
                "caption": (caption if use_icons else strip_tg_emoji_html(caption))[:1024],
                "parse_mode": "HTML",
                "reply_markup": json.dumps(cur_kb),
            }
            try:
                res = await asyncio.to_thread(
                    _http_post_multipart_sync,
                    url,
                    fields,
                    "photo",
                    "captcha.png",
                    "image/png",
                    png_bytes,
                )
                if res.get("ok"):
                    return res
            except Exception as e:
                print("[captcha photo err]", e)

    return await send_panel(
        chat_id,
        f"{caption}\n\n<b>{b_text('Target Emoji')}:</b> <code>{target_emoji}</code>",
        kb_rows,
    )


async def send_qr_invoice(chat_id, amount: float, plan_key: str):
    photo_bytes, fname, mime_type, upi_url = generate_upi_qr(amount, f"VIP-{plan_key}-{chat_id}")
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    bot_name = get_bot_display_name()

    caption = (
        f"{E_DIAM} <b>{b_text(bot_name)} — {b_text('UPI QR PAYMENT')}</b> {E_CROWN}\n\n"
        f"<blockquote>"
        f"💰 <b>{b_text('Amount')}:</b> <code>₹{amount:.2f}</code>\n"
        f"🆔 <b>{b_text('UPI ID')}:</b> <code>{get_upi_id()}</code>\n"
        f"👤 <b>{b_text('Payee')}:</b> <code>{get_upi_name()}</code>\n"
        f"🔗 <b>{b_text('UPI Link')}:</b> <code>{upi_url}</code>\n\n"
        f"1. Kisi bhi UPI App se QR scan karein.\n"
        f"2. Exact <code>₹{amount:.2f}</code> pay karein aur <b>12-digit UTR</b> copy karein.\n"
        f"3. Niche <b>{b_text('Submit UTR')}</b> par click karke UTR bhejein."
        f"</blockquote>"
    )

    kb = {
        "inline_keyboard": [
            [c_btn(b_text("Submit UTR", icon_emoji_id="5206607081334906820"), callback_data=f"sub_utr_{plan_key}_{amount}", icon_emoji_id="5206607081334906820", style="green")],
            [c_btn(b_text("Back To Premium", icon_emoji_id="5210952531676504517"), callback_data="premium_menu", icon_emoji_id="5341715473882955310", style="red")],
        ]
    }

    if qrcode is None:
        return await send_panel(chat_id, caption, kb["inline_keyboard"])

    endpoint = url if mime_type == "image/png" else f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument"
    file_key = "photo" if mime_type == "image/png" else "document"
    for use_icons in (True, False):
        cur_kb = {"inline_keyboard": kb["inline_keyboard"] if use_icons else strip_button_extras(kb["inline_keyboard"])}
        fields = {
            "chat_id": str(chat_id),
            "caption": (caption if use_icons else strip_tg_emoji_html(caption))[:1024],
            "parse_mode": "HTML",
            "reply_markup": json.dumps(cur_kb),
        }
        try:
            res = await asyncio.to_thread(
                _http_post_multipart_sync,
                endpoint,
                fields,
                file_key,
                fname,
                mime_type,
                photo_bytes,
            )
            if res.get("ok"):
                return res
        except Exception as e:
            print("[send_qr_invoice] err:", e)

    return await send_panel(chat_id, caption, kb["inline_keyboard"])


async def edit_menu(chat_id, msg_id, text, buttons):
    kb = sanitize_buttons(buttons)
    text = clean_no_star(text)
    payload = {
        "chat_id": chat_id,
        "message_id": msg_id,
        "caption": text,
        "parse_mode": "HTML",
    }
    if kb:
        payload["reply_markup"] = {"inline_keyboard": kb}
    res = await bot_api("editMessageCaption", payload)
    if res.get("ok") or "message is not modified" in str(res).lower():
        return res
    payload_txt = {
        "chat_id": chat_id,
        "message_id": msg_id,
        "text": text,
        "parse_mode": "HTML",
    }
    if kb:
        payload_txt["reply_markup"] = {"inline_keyboard": kb}
    res = await bot_api("editMessageText", payload_txt)
    if res.get("ok") or "message is not modified" in str(res).lower():
        return res
    payload_txt["text"] = strip_tg_emoji_html(text)
    if kb:
        payload_txt["reply_markup"] = {"inline_keyboard": strip_button_icons(kb)}
    res = await bot_api("editMessageText", payload_txt)
    if res.get("ok") or "message is not modified" in str(res).lower():
        return res
    if kb:
        payload_txt["reply_markup"] = {"inline_keyboard": strip_button_extras(kb)}
        res = await bot_api("editMessageText", payload_txt)
        if res.get("ok") or "message is not modified" in str(res).lower():
            return res
    if not res.get("ok"):
        return await send_panel(chat_id, text, buttons)
    return res


async def send_panel(chat_id, text, buttons=None):
    kb = sanitize_buttons(buttons)
    text = clean_no_star(text)
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if kb:
        payload["reply_markup"] = {"inline_keyboard": kb}
    res = await bot_api("sendMessage", payload)
    if res.get("ok"):
        return res
    if kb:
        payload["reply_markup"] = {"inline_keyboard": strip_button_icons(kb)}
        res = await bot_api("sendMessage", payload)
        if res.get("ok"):
            return res
        payload["reply_markup"] = {"inline_keyboard": strip_button_extras(kb)}
        res = await bot_api("sendMessage", payload)
        if res.get("ok"):
            return res
    plain = strip_tg_emoji_html(text)
    payload["text"] = plain
    res = await bot_api("sendMessage", payload)
    if res.get("ok"):
        return res
    payload.pop("parse_mode", None)
    payload["text"] = plain
    res = await bot_api("sendMessage", payload)
    if not res.get("ok"):
        try:
            from telethon.tl.types import ReplyInlineMarkup, KeyboardButtonRow, KeyboardButtonCallback, KeyboardButtonUrl

            rows = []
            if kb:
                for row in strip_button_extras(kb):
                    btns = []
                    for b in row:
                        if b.get("callback_data"):
                            btns.append(KeyboardButtonCallback(b["text"], b["callback_data"].encode()))
                        elif b.get("url"):
                            btns.append(KeyboardButtonUrl(b["text"], b["url"]))
                    if btns:
                        rows.append(KeyboardButtonRow(btns))
            markup = ReplyInlineMarkup(rows) if rows else None
            await bot.send_message(chat_id, plain, buttons=markup, link_preview=False)
            return {"ok": True}
        except Exception as e:
            print("[send_panel] telethon fallback fail:", e)
    return res


def serialize_entities(entities):
    if not entities:
        return "[]"
    out = []
    for e in entities:
        item = {"type": type(e).__name__, "offset": e.offset, "length": e.length}
        if isinstance(e, MessageEntityCustomEmoji):
            item["document_id"] = e.document_id
        elif isinstance(e, MessageEntityTextUrl):
            item["url"] = e.url
        elif isinstance(e, MessageEntityPre):
            item["language"] = getattr(e, "language", "")
        out.append(item)
    return json.dumps(out)


def deserialize_entities(json_str):
    if not json_str:
        return None
    try:
        data = json.loads(json_str)
    except Exception:
        return None
    out = []
    for item in data:
        t = item.get("type")
        o, l = item.get("offset", 0), item.get("length", 0)
        if t == "MessageEntityCustomEmoji":
            out.append(MessageEntityCustomEmoji(offset=o, length=l, document_id=item["document_id"]))
        elif t == "MessageEntityBold":
            out.append(MessageEntityBold(offset=o, length=l))
        elif t == "MessageEntityItalic":
            out.append(MessageEntityItalic(offset=o, length=l))
        elif t == "MessageEntityCode":
            out.append(MessageEntityCode(offset=o, length=l))
        elif t == "MessageEntityPre":
            out.append(MessageEntityPre(offset=o, length=l, language=item.get("language", "")))
        elif t == "MessageEntityTextUrl":
            out.append(MessageEntityTextUrl(offset=o, length=l, url=item.get("url", "")))
        elif t == "MessageEntityStrike":
            out.append(MessageEntityStrike(offset=o, length=l))
        elif t == "MessageEntityUnderline":
            out.append(MessageEntityUnderline(offset=o, length=l))
        elif t == "MessageEntitySpoiler":
            out.append(MessageEntitySpoiler(offset=o, length=l))
        elif t == "MessageEntityBlockquote":
            out.append(MessageEntityBlockquote(offset=o, length=l))
    return out if out else None


DB_FILE = f"bot_data_{_BOT_ID}.db"
conn = sqlite3.connect(DB_FILE, check_same_thread=False, timeout=30.0)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA journal_mode=WAL;")
conn.execute("PRAGMA busy_timeout=30000;")
cursor = conn.cursor()

DEFAULT_AD = "🚀 SHADOW ADS BOT!"
DEFAULT_DM = "🚀 SHADOW ADS BOT! Drop Your Message ⚡"
DEFAULT_GC = "🚀 SHADOW ADS BOT! Check DM Or Bio ⚡"
DEFAULT_FWD = "🚀 SHADOW ADS BOT DM BROADCAST!"

cursor.execute(f"""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    ad_mode TEXT DEFAULT 'text',
    ad_content TEXT DEFAULT '{DEFAULT_AD}',
    ad_entities TEXT DEFAULT '[]',
    ad_photo TEXT DEFAULT NULL,
    interval INTEGER DEFAULT 300,
    status INTEGER DEFAULT 0,
    dm_reply INTEGER DEFAULT 0,
    dm_reply_text TEXT DEFAULT '{DEFAULT_DM}',
    dm_entities TEXT DEFAULT '[]',
    gc_reply INTEGER DEFAULT 0,
    gc_reply_text TEXT DEFAULT '{DEFAULT_GC}',
    gc_entities TEXT DEFAULT '[]',
    balance REAL DEFAULT 0.0,
    premium_until REAL DEFAULT 0.0,
    referred_by INTEGER DEFAULT 0,
    referrals_count INTEGER DEFAULT 0,
    is_admin_db INTEGER DEFAULT 0,
    fwd_msg_mode TEXT DEFAULT 'text',
    fwd_msg_text TEXT DEFAULT '{DEFAULT_FWD}',
    fwd_msg_entities TEXT DEFAULT '[]',
    fwd_msg_photo TEXT DEFAULT NULL,
    jr_reply_text TEXT DEFAULT '',
    jr_entities TEXT DEFAULT '[]'
)
""")

for col_def in [
    ("balance", "REAL DEFAULT 0.0"),
    ("premium_until", "REAL DEFAULT 0.0"),
    ("referred_by", "INTEGER DEFAULT 0"),
    ("referrals_count", "INTEGER DEFAULT 0"),
    ("is_admin_db", "INTEGER DEFAULT 0"),
    ("fwd_msg_mode", "TEXT DEFAULT 'text'"),
    ("fwd_msg_text", f"TEXT DEFAULT '{DEFAULT_FWD}'"),
    ("fwd_msg_entities", "TEXT DEFAULT '[]'"),
    ("fwd_msg_photo", "TEXT DEFAULT NULL"),
    ("jr_reply_text", "TEXT DEFAULT ''"),
    ("jr_entities", "TEXT DEFAULT '[]'"),
    ("last_mystery_ts", "REAL DEFAULT 0.0"),
    ("mystery_today_count", "INTEGER DEFAULT 0"),
    ("last_dice_ts", "REAL DEFAULT 0.0"),
    ("dice_today_count", "INTEGER DEFAULT 0"),
    ("total_forwarded_count", "INTEGER DEFAULT 0"),
    ("jr_msg_mode", "TEXT DEFAULT 'text'"),
    ("jr_msg_photo", "TEXT DEFAULT NULL"),
    ("is_verified", "INTEGER DEFAULT 0"),
]:
    try:
        cursor.execute(f"ALTER TABLE users ADD COLUMN {col_def[0]} {col_def[1]}")
        conn.commit()
    except Exception:
        pass

cursor.execute("""
CREATE TABLE IF NOT EXISTS deposits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    plan_key TEXT,
    amount REAL,
    utr TEXT UNIQUE,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS bot_settings (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")

cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('force_sub_enabled', '0')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('force_sub_channel', '')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('force_sub_link', '')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('bot_display_name', 'SHADOW ADS BOT')")
try:
    cursor.execute("UPDATE bot_settings SET value = 'SHADOW ADS BOT' WHERE key = 'bot_display_name' AND value = 'SLASH ADS BOT'")
    conn.commit()
except Exception:
    pass
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('dashboard_photo', '')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('jr_send_delay', '0.0001')")
cursor.execute(f"INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('jr_free_limit', '{FREE_JR_LIMIT}')")
# Force upgrade old low limits (e.g. 199) to new default
try:
    cursor.execute("UPDATE bot_settings SET value = ? WHERE key = 'jr_free_limit' AND CAST(value AS REAL) < 500", (str(FREE_JR_LIMIT),))
    conn.commit()
except Exception:
    pass
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('new_user_free_days', '1')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('mystery_daily_limit', '1')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('mystery_reward_days', '1')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('mystery_reward_cash', '5')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('mystery_box_title', 'DAILY MYSTERY BOX')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('dice_daily_limit', '3')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('fwd_send_delay', '2.0')")
cursor.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('gc_send_delay', '2.5')")

cursor.execute("""
CREATE TABLE IF NOT EXISTS force_channels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_ref TEXT UNIQUE,
    invite_link TEXT,
    title TEXT DEFAULT ''
)
""")
conn.commit()

# Migrate legacy single force_sub_channel if present
_legacy_ch = get_setting("force_sub_channel", "").strip() if "get_setting" in globals() else ""

cursor.execute("""
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    phone TEXT,
    session_str TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS promocodes (
    code TEXT PRIMARY KEY,
    days INTEGER DEFAULT 0,
    cash REAL DEFAULT 0.0,
    max_uses INTEGER DEFAULT 1,
    used_count INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS promo_claims (
    user_id INTEGER,
    code TEXT,
    PRIMARY KEY (user_id, code)
)
""")
conn.commit()

user_states = {}
running_ads_tasks = {}
active_userbot_clients = {}
userbot_tasks = {}
dm_replied_cache = {}
gc_cooldown_cache = {}
user_logs = {}
jr_campaigns = {}


def get_setting(key, default=""):
    cursor.execute("SELECT value FROM bot_settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    return row[0] if row else default


def set_setting(key, value):
    cursor.execute("INSERT OR REPLACE INTO bot_settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()


def get_jr_free_limit():
    try:
        return int(float(get_setting("jr_free_limit", str(FREE_JR_LIMIT)) or FREE_JR_LIMIT))
    except Exception:
        return FREE_JR_LIMIT


def get_new_user_free_days() -> float:
    try:
        return float(get_setting("new_user_free_days", "1") or 1.0)
    except Exception:
        return 1.0


def get_mystery_daily_limit() -> int:
    try:
        return max(1, int(float(get_setting("mystery_daily_limit", "1") or 1)))
    except Exception:
        return 1


def get_mystery_reward_days() -> float:
    try:
        return float(get_setting("mystery_reward_days", "1") or 1.0)
    except Exception:
        return 1.0


def get_mystery_reward_cash() -> float:
    try:
        return float(get_setting("mystery_reward_cash", "5") or 5.0)
    except Exception:
        return 5.0


def get_mystery_box_title() -> str:
    return (get_setting("mystery_box_title", "DAILY MYSTERY BOX") or "DAILY MYSTERY BOX").strip()


def get_dice_daily_limit() -> int:
    try:
        return max(1, int(float(get_setting("dice_daily_limit", "3") or 3)))
    except Exception:
        return 3


def get_jr_delay():
    try:
        v = float(get_setting("jr_send_delay", str(JR_SEND_DELAY)) or JR_SEND_DELAY)
        if v < 0 or v > 5:
            return float(JR_SEND_DELAY)
        return v
    except Exception:
        return float(JR_SEND_DELAY)


def get_fwd_delay():
    try:
        v = float(get_setting("fwd_send_delay", "2.0") or 2.0)
        if v < 0 or v > 60:
            return 2.0
        return v
    except Exception:
        return 2.0


def get_gc_delay():
    try:
        v = float(get_setting("gc_send_delay", "2.5") or 2.5)
        if v < 0 or v > 60:
            return 2.5
        return v
    except Exception:
        return 2.5


def get_upi_id():
    return get_setting("upi_id", UPI_ID) or UPI_ID


def get_upi_name():
    return get_setting("upi_name", UPI_NAME) or UPI_NAME


def get_support_user():
    u = get_setting("support_user", OWNER_USERNAME) or OWNER_USERNAME
    if u and not str(u).startswith("@"):
        u = "@" + str(u).replace("https://t.me/", "").strip()
    return u


def get_referral_bonus():
    try:
        return float(get_setting("referral_bonus", str(REFERRAL_BONUS_INR)) or REFERRAL_BONUS_INR)
    except Exception:
        return float(REFERRAL_BONUS_INR)


def get_bot_display_name():
    return get_setting("bot_display_name", "SHADOW ADS BOT")


def get_dashboard_photo():
    p = get_setting("dashboard_photo", "").strip()
    if p and os.path.exists(p):
        return p
    if os.path.exists("shadow_banner.jpg"):
        return "shadow_banner.jpg"
    return None


def add_log(user_id, text):
    if user_id not in user_logs:
        user_logs[user_id] = []
    t_str = datetime.now().strftime("%H:%M:%S")
    user_logs[user_id].append(f"[{t_str}] {b_text(text)}")
    if len(user_logs[user_id]) > 15:
        user_logs[user_id].pop(0)


def get_user(user_id):
    row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    keys = set(row.keys())
    def _col(name, default):
        if name not in keys:
            return default
        val = row[name]
        return default if val is None else val

    return {
        "user_id": _col("user_id", user_id),
        "ad_mode": _col("ad_mode", "text"),
        "ad_content": _col("ad_content", DEFAULT_AD),
        "ad_entities": _col("ad_entities", "[]"),
        "ad_photo": _col("ad_photo", None),
        "interval": _col("interval", 300),
        "status": _col("status", 0),
        "dm_reply": _col("dm_reply", 0),
        "dm_reply_text": _col("dm_reply_text", DEFAULT_DM),
        "dm_entities": _col("dm_entities", "[]"),
        "gc_reply": _col("gc_reply", 0),
        "gc_reply_text": _col("gc_reply_text", DEFAULT_GC),
        "gc_entities": _col("gc_entities", "[]"),
        "balance": float(_col("balance", 0.0)),
        "premium_until": float(_col("premium_until", 0.0)),
        "referred_by": int(_col("referred_by", 0)),
        "referrals_count": int(_col("referrals_count", 0)),
        "is_admin_db": int(_col("is_admin_db", 0)),
        "fwd_msg_mode": _col("fwd_msg_mode", "text"),
        "fwd_msg_text": _col("fwd_msg_text", DEFAULT_FWD),
        "fwd_msg_entities": _col("fwd_msg_entities", "[]"),
        "fwd_msg_photo": _col("fwd_msg_photo", None),
        "jr_reply_text": _col("jr_reply_text", ""),
        "jr_entities": _col("jr_entities", "[]"),
        "last_mystery_ts": float(_col("last_mystery_ts", 0.0)),
        "mystery_today_count": int(_col("mystery_today_count", 0)),
        "last_dice_ts": float(_col("last_dice_ts", 0.0)),
        "dice_today_count": int(_col("dice_today_count", 0)),
        "total_forwarded_count": int(_col("total_forwarded_count", 0)),
        "jr_msg_mode": _col("jr_msg_mode", "text"),
        "jr_msg_photo": _col("jr_msg_photo", None),
    }


def is_admin(user_id: int) -> bool:
    if user_id in ADMIN_IDS:
        return True
    u = get_user(user_id)
    return u["is_admin_db"] == 1


def has_premium(user_id: int) -> bool:
    if is_admin(user_id):
        return True
    u = get_user(user_id)
    return u["premium_until"] > time.time()


def get_premium_status_text(user_id: int) -> str:
    if is_admin(user_id):
        return f"♾️ {b_text('Unlimited Admin')} {E_CROWN}"
    u = get_user(user_id)
    rem = u["premium_until"] - time.time()
    if rem <= 0:
        return f"{b_text('Free / Expired')} {E_CROSS}"
    days = int(rem // 86400)
    hours = int((rem % 86400) // 3600)
    mins = int((rem % 3600) // 60)
    if days > 0:
        return f"{b_text('Active')} ({days}d {hours}h) {E_DIAM}"
    return f"{b_text('Active')} ({hours}h {mins}m) {E_DIAM}"


def add_premium_days(user_id: int, days: float):
    u = get_user(user_id)
    now = time.time()
    base = max(now, u["premium_until"])
    new_exp = base + (days * 86400)
    cursor.execute("UPDATE users SET premium_until = ? WHERE user_id = ?", (new_exp, user_id))
    conn.commit()
    return new_exp


def get_accounts(user_id):
    cursor.execute("SELECT id, phone, session_str FROM accounts WHERE user_id = ?", (user_id,))
    return cursor.fetchall()


async def get_total_dms_count(user_id: int) -> int:
    accs = get_accounts(user_id)
    if not accs:
        return 0
    total = 0
    for acc_id, phone, session_str in accs:
        client = await ensure_account_client(user_id, acc_id, phone, session_str)
        if not client:
            continue
        try:
            async for dialog in client.iter_dialogs(limit=250):
                ent = getattr(dialog, "entity", None)
                if dialog.is_user and ent and not getattr(ent, "bot", False) and not getattr(ent, "is_self", False):
                    total += 1
        except Exception:
            pass
    return total


def get_force_channels():
    # Auto-migrate legacy single channel if table is empty
    cursor.execute("SELECT COUNT(*) FROM force_channels")
    if cursor.fetchone()[0] == 0:
        leg_ch = get_setting("force_sub_channel", "").strip()
        leg_lk = get_setting("force_sub_link", "").strip()
        if leg_ch:
            if not leg_lk:
                leg_lk = leg_ch if leg_ch.startswith("http") else f"https://t.me/{leg_ch.lstrip('@')}"
            cursor.execute(
                "INSERT OR IGNORE INTO force_channels (channel_ref, invite_link, title) VALUES (?, ?, ?)",
                (leg_ch, leg_lk, leg_ch),
            )
            conn.commit()
    cursor.execute("SELECT id, channel_ref, invite_link, title FROM force_channels ORDER BY id ASC")
    return cursor.fetchall()


async def get_missing_force_channels(user_id: int):
    if is_admin(user_id):
        return []
    if get_setting("force_sub_enabled", "0") != "1":
        return []
    channels = get_force_channels()
    if not channels:
        return []
    missing = []
    for cid, ch_ref, inv_link, title in channels:
        chat_target = ch_ref.strip()
        if chat_target.startswith("https://t.me/") and not "/+" in chat_target and not "joinchat" in chat_target:
            chat_target = "@" + chat_target.split("https://t.me/")[1].split("/")[0]
        try:
            res = await bot_api("getChatMember", {"chat_id": chat_target, "user_id": user_id})
            if res.get("ok"):
                status = res.get("result", {}).get("status", "")
                if status in ("creator", "administrator", "member", "restricted"):
                    continue
            missing.append((cid, ch_ref, inv_link, title or ch_ref))
        except Exception:
            missing.append((cid, ch_ref, inv_link, title or ch_ref))
    return missing


async def check_force_sub(user_id: int) -> bool:
    missing = await get_missing_force_channels(user_id)
    return len(missing) == 0


def get_force_sub_markup(missing_channels=None):
    rows = []
    ch_list = missing_channels if missing_channels is not None else get_force_channels()
    for idx, item in enumerate(ch_list, start=1):
        _, ch_ref, inv_link, title = item
        link = (inv_link or "").strip()
        if not link:
            clean_ch = ch_ref.replace("@", "").strip()
            link = clean_ch if clean_ch.startswith("http") else f"https://t.me/{clean_ch}"
        btn_label = f"Join Channel {idx} ({title[:16]})" if title and title != ch_ref else f"Join Channel {idx}"
        rows.append([
            c_btn(
                b_text(btn_label),
                url=link,
                icon_emoji_id="5454182070156794055",
                style="blue",
            )
        ])
    rows.append([
        c_btn(
            b_text("Verify & Continue"),
            callback_data="check_joined",
            icon_emoji_id="5206607081334906820",
            style="green",
        )
    ])
    return rows


async def sync_menu_button():
    return await bot_api("setChatMenuButton", {"menu_button": {"type": "commands"}})


# ================= DASHBOARD & MENUS =================
async def get_dashboard_caption(user_id):
    u = get_user(user_id)
    accs = get_accounts(user_id)
    max_acc_str = "∞" if is_admin(user_id) else str(MAX_ACCOUNTS)
    bot_name = get_bot_display_name()
    total_dms = await get_total_dms_count(user_id)

    ad_map = {
        "saved": f"{b_text('Saved Msg')} {E_DIAM}",
        "link": f"{b_text('Channel Post')} {E_STAR}",
        "photo": f"{b_text('Photo + Text')} {E_FIRE}",
        "text": f"{b_text('Text Set')} {E_CHECK}",
    }
    ad_str = ad_map.get(u["ad_mode"], f"{b_text('Not Set')} {E_CROSS}")

    fwd_map = {
        "saved": f"{b_text('Saved')} {E_DIAM}",
        "link": f"{b_text('Link')} {E_STAR}",
        "photo": f"{b_text('Photo')} {E_FIRE}",
    }
    fwd_str = fwd_map.get(u["fwd_msg_mode"], f"{b_text('Text')} {E_CHECK}")

    st_str = f"{b_text('Running')} {E_CHECK}" if u["status"] == 1 else f"{b_text('Paused')} {E_CROSS}"
    dm_str = f"{b_text('ON Loop')} {E_CHECK}" if u["dm_reply"] == 1 else f"{b_text('OFF')} {E_CROSS}"
    gc_str = f"{b_text('ON')} {E_CHECK}" if u["gc_reply"] == 1 else f"{b_text('OFF')} {E_CROSS}"
    prem_str = get_premium_status_text(user_id)
    bal_str = f"♾️ {b_text('Unlimited')}" if is_admin(user_id) else f"₹{u['balance']:.2f}"

    jr_map = {
        "saved": f"{b_text('Saved Msg')} {E_DIAM}",
        "link": f"{b_text('Post Link')} {E_STAR}",
        "photo": f"{b_text('Photos + Text')} {E_FIRE}",
    }
    jr_str = jr_map.get(u.get("jr_msg_mode", "text"), f"{b_text('Text Set') if (u.get('jr_reply_text') or '').strip() else b_text('Not Set')} {E_CHECK if (u.get('jr_reply_text') or '').strip() else E_CROSS}")

    return (
        f"{E_ROCKET} <b>{b_text(bot_name)}</b> {E_CROWN}\n"
        f"<i>{b_text('All-In-One Telegram Automation Suite')}</i>\n\n"
        f"<blockquote>"
        f"{E_USER} <b>{b_text('User ID')}:</b> <code>{user_id}</code>\n"
        f"{E_COIN} <b>{b_text('Wallet')}:</b> <code>{bal_str}</code>\n"
        f"{E_DIAM} <b>{b_text('VIP Status')}:</b> {prem_str}\n"
        f"{E_ROBOT} <b>{b_text('Hosted Accounts')}:</b> <code>{len(accs)}/{max_acc_str}</code>\n"
        f"{E_CHAT} <b>{b_text('Active DMs')}:</b> <code>{total_dms}</code> | <b>{b_text('Sent')}:</b> <code>{u.get('total_forwarded_count', 0)}</code>"
        f"</blockquote>\n\n"
        f"<blockquote>"
        f"{E_ROCKET} <b>{b_text('DMs Forward')}:</b> {fwd_str}\n"
        f"{E_CART} <b>{b_text('Group Ads')}:</b> {ad_str} ({st_str})\n"
        f"{E_FIRE} <b>{b_text('Join Request')}:</b> {jr_str}\n"
        f"{E_GEAR} <b>{b_text('Auto Reply')}:</b> DM {dm_str} | GC {gc_str}\n"
        f"{E_BELL} <b>{b_text('Cycle / Speed')}:</b> <code>{u['interval']}s / {get_fwd_delay()}s / {get_gc_delay()}s</code>"
        f"</blockquote>"
    )


def get_dashboard_buttons(user_id):
    u = get_user(user_id)
    clean_sup = str(get_support_user() or "").replace("@", "").strip()
    support_url = f"https://t.me/{clean_sup}" if clean_sup else "https://t.me/"

    rows = [
        [
            c_btn(b_text("Add Hosted Account"), callback_data="add_acc", style="green", icon_emoji_id="5373012449597335010"),
            c_btn(b_text("My Accounts"), callback_data="my_acc", style="blue", icon_emoji_id="5373097803499402835"),
        ],
        [
            c_btn(b_text("Remove Hosted Account"), callback_data="del_acc", style="red", icon_emoji_id="5210952531676504517"),
        ],
        [
            c_btn(b_text("Start Group Ads"), callback_data="start_ads", style="green", icon_emoji_id="5445284980978621387"),
            c_btn(b_text("Set GC Message"), callback_data="set_ad", style="blue", icon_emoji_id="5397782960512444700"),
        ],
        [
            c_btn(b_text("Set Ads Timing"), callback_data="set_interval", style="blue", icon_emoji_id="5454182070156794055"),
            c_btn(b_text("Stop Group Ads"), callback_data="stop_ads", style="red", icon_emoji_id="5210952531676504517"),
        ],
        [
            c_btn(b_text("Forward DMs (Photos + Text)"), callback_data="set_fwd_msg", style="green", icon_emoji_id="5445284980978621387"),
        ],
        [
            c_btn(b_text("Join Request DMs"), callback_data="jr_panel", style="green", icon_emoji_id="5424972470023104089"),
            c_btn(b_text("Accept Requests"), callback_data="jr_accept_ask", style="blue", icon_emoji_id="5206607081334906820"),
        ],
        [
            c_btn(b_text("DM Auto Reply"), callback_data="dm_toggle", style="green" if u["dm_reply"] == 1 else "blue", icon_emoji_id="5341715473882955310"),
            c_btn(b_text("Set DM Reply"), callback_data="dm_set_text", style="blue", icon_emoji_id="5465300082628763143"),
        ],
        [
            c_btn(b_text("GC Auto Reply"), callback_data="gc_toggle", style="green" if u["gc_reply"] == 1 else "blue", icon_emoji_id="5465300082628763143"),
            c_btn(b_text("Set GC Reply"), callback_data="gc_set_text", style="blue", icon_emoji_id="5465300082628763143"),
        ],
        [
            c_btn(b_text("VIP Premium Plans"), callback_data="premium_menu", style="green", icon_emoji_id="5427009714745517609"),
            c_btn(b_text("Refer & Earn"), callback_data="refer_menu", style="blue", icon_emoji_id="5373097803499402835"),
        ],
        [
            c_btn(b_text("Mystery Box"), callback_data="mystery_box", style="green", icon_emoji_id="5397782960512444700"),
            c_btn(b_text("Play Dice"), callback_data="dice_menu", style="blue", icon_emoji_id="5447410659077661506"),
        ],
        [
            c_btn(b_text("Activity Logs"), callback_data="logs", style="blue", icon_emoji_id="5341715473882955310"),
        ],
        [
            c_btn(b_text("Refresh"), callback_data="refresh", style="green", icon_emoji_id="5328150786046175119"),
            c_btn(b_text("How To Use"), callback_data="terms_how_to_use", style="blue", icon_emoji_id="5373098009640836781"),
            *(
                [c_btn(b_text("Support"), url=support_url, style="red", icon_emoji_id="5465300082628763143")]
                if clean_sup else []
            ),
        ],
    ]
    if is_admin(user_id):
        rows.append([
            c_btn(b_text("Admin Control Panel", icon_emoji_id="5368324170671202286"), callback_data="admin_panel", style="red", icon_emoji_id="5368324170671202286")
        ])
    return rows


async def send_dashboard_view(chat_id, user_id, msg_id=None):
    try:
        caption = await get_dashboard_caption(user_id)
        buttons = get_dashboard_buttons(user_id)
        photo_path = get_dashboard_photo()
        kb = sanitize_buttons(buttons)

        if msg_id:
            res = await edit_menu(chat_id, msg_id, caption, buttons)
            if res and res.get("ok"):
                return res

        res = await send_panel(chat_id, caption, buttons)
        if res and res.get("ok"):
            return res

        if photo_path and os.path.exists(photo_path):
            try:
                with open(photo_path, "rb") as f:
                    p_bytes = f.read()
                fields = {
                    "chat_id": str(chat_id),
                    "caption": strip_tg_emoji_html(caption)[:1024],
                    "parse_mode": "HTML",
                }
                if kb:
                    fields["reply_markup"] = json.dumps({"inline_keyboard": strip_button_icons(kb)})
                url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
                return await asyncio.to_thread(
                    _http_post_multipart_sync,
                    url,
                    fields,
                    "photo",
                    "dashboard.jpg",
                    "image/jpeg",
                    p_bytes,
                )
            except Exception as e:
                print("[dashboard photo err]", e)

        return res
    except Exception as e:
        print("[send_dashboard_view]", e)
        try:
            await send_panel(chat_id, f"Dashboard error: {e}\nTry /start again.")
        except Exception:
            pass
        return {"ok": False}


async def ensure_account_client(user_id, acc_id, phone, session_str):
    existing = active_userbot_clients.get(acc_id)
    if existing and existing.is_connected():
        return existing

    client = None
    try:
        client = TelegramClient(StringSession(session_str), API_ID, API_HASH)
        await client.connect()
        if not await client.is_user_authorized():
            await client.disconnect()
            add_log(user_id, f"{phone}: Session Expired")
            return None

        dm_replied_cache.setdefault(acc_id, {})

        @client.on(events.NewMessage(incoming=True))
        async def _incoming_handler(event):
            if event.out or not has_premium(user_id):
                return
            curr_u = get_user(user_id)

            if event.is_private and curr_u["dm_reply"] == 1:
                sender = await event.get_sender()
                if sender and (getattr(sender, "bot", False) or getattr(sender, "is_self", False)):
                    return
                if ONLINE_SKIP_DM:
                    try:
                        me = await client.get_me()
                        if isinstance(getattr(me, "status", None), UserStatusOnline):
                            return
                    except Exception:
                        pass
                now = time.time()
                last_time = dm_replied_cache[acc_id].get(event.sender_id, 0)
                if now - last_time < DM_COOLDOWN:
                    return
                dm_replied_cache[acc_id][event.sender_id] = now
                try:
                    ents = deserialize_entities(curr_u["dm_entities"])
                    await client.send_message(
                        event.chat_id,
                        curr_u["dm_reply_text"],
                        reply_to=event.id,
                        formatting_entities=ents,
                    )
                    add_log(user_id, f"DM Loop Replied -> {phone}")
                except Exception as e:
                    add_log(user_id, f"DM Err: {str(e)[:22]}")

            elif (event.is_group or event.is_channel) and curr_u["gc_reply"] == 1:
                if event.mentioned:
                    sender = await event.get_sender()
                    if sender and (getattr(sender, "bot", False) or getattr(sender, "is_self", False)):
                        return
                    now = time.time()
                    key = (acc_id, event.chat_id, event.sender_id)
                    if now - gc_cooldown_cache.get(key, 0) < GC_COOLDOWN:
                        return
                    gc_cooldown_cache[key] = now
                    try:
                        ents = deserialize_entities(curr_u["gc_entities"])
                        await client.send_message(
                            event.chat_id,
                            curr_u["gc_reply_text"],
                            reply_to=event.id,
                            formatting_entities=ents,
                        )
                        add_log(user_id, f"GC Replied ({phone})")
                    except Exception:
                        pass

        active_userbot_clients[acc_id] = client
        userbot_tasks[acc_id] = asyncio.create_task(client.run_until_disconnected())
        add_log(user_id, f"Listener Active: {phone}")
        return client
    except Exception as e:
        add_log(user_id, f"Conn Err ({phone}): {str(e)[:18]}")
        return None


async def sync_autoreply_clients(user_id):
    if not has_premium(user_id):
        return
    accs = get_accounts(user_id)
    for acc_id, phone, session_str in accs:
        await ensure_account_client(user_id, acc_id, phone, session_str)


def apply_premium_font(text: str, style: str) -> str:
    if not text or not style or style == "normal":
        return text
    ranges = {
        "bold": (0x1D400, 0x1D41A),        # 𝐁𝐨𝐥𝐝 𝐒𝐞𝐫𝐢𝐟
        "italic": (0x1D434, 0x1D44E),      # 𝐼𝑡𝑎𝑙𝑖𝑐 𝑆𝑒𝑟𝑖𝑓
        "bold_italic": (0x1D468, 0x1D482), # 𝑩𝒐𝒍𝒅 𝑰𝒕𝒂𝒍𝒊𝒄
        "script": (0x1D49C, 0x1D4B6),      # 𝒮𝒸𝓇𝒾𝓅𝓉
        "bold_script": (0x1D4D0, 0x1D4EA), # 𝓑𝓸𝓵𝓭 𝓢𝓬𝓻𝓲𝓹𝓽
        "fraktur": (0x1D504, 0x1D51E),     # 𝔉𝔯𝔞𝔨𝔱𝔲𝔯
        "sans": (0x1D5A0, 0x1D5BA),        # 𝖲𝖺𝗇𝗌
        "sans_bold": (0x1D5D4, 0x1D5EE),   # 𝗕𝗼𝗹𝗱 𝗦𝗮𝗻𝘀
        "sans_italic": (0x1D608, 0x1D622), # 𝘐𝘵𝘢𝘭𝘪𝘤 𝘚𝘢𝘯𝘴
        "mono": (0x1D670, 0x1D68A),        # 𝙼𝚘𝚗𝚘𝚜𝚙𝚊𝚌𝚎
    }
    rng = ranges.get(style.lower().strip())
    if not rng:
        return text
    up_base, lo_base = rng
    out = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(chr(up_base + ord(ch) - ord("A")))
        elif "a" <= ch <= "z":
            out.append(chr(lo_base + ord(ch) - ord("a")))
        else:
            out.append(ch)
    return "".join(out)


def _process_font_prefixes(text: str, entities):
    if not text:
        return text, entities
    m = re.match(r"^\[(bold|italic|bold_italic|script|bold_script|fraktur|sans|sans_bold|sans_italic|mono)\]\s*", text, re.IGNORECASE)
    if not m:
        return text, entities
    style_name = m.group(1).lower()
    prefix_len = len(m.group(0))
    body = text[prefix_len:]
    styled_body = apply_premium_font(body, style_name)
    shifted = []
    if entities:
        for e in entities:
            off = getattr(e, "offset", 0) - prefix_len
            ln = getattr(e, "length", 0)
            if off >= 0 and ln > 0:
                if isinstance(e, MessageEntityCustomEmoji):
                    shifted.append(MessageEntityCustomEmoji(offset=off, length=ln, document_id=e.document_id))
                elif isinstance(e, MessageEntityTextUrl):
                    shifted.append(MessageEntityTextUrl(offset=off, length=ln, url=e.url))
                elif isinstance(e, MessageEntityPre):
                    shifted.append(MessageEntityPre(offset=off, length=ln, language=getattr(e, "language", "")))
                else:
                    try:
                        shifted.append(type(e)(offset=off, length=ln))
                    except Exception:
                        pass
    return styled_body, (shifted if shifted else None)


def _personalize_text_and_entities(raw_text, entities, item):
    if not raw_text:
        return raw_text, entities
    if item is None or not any(k in raw_text for k in ("{first_name}", "{username}", "{user_id}")):
        return raw_text, entities
    if isinstance(item, int):
        fname = "Friend"
        uname = f"user_{item}"
        uid = str(item)
    else:
        fname = (getattr(item, "first_name", None) or "Friend").strip()
        uname = f"@{item.username}" if getattr(item, "username", None) else fname
        uid = str(getattr(item, "id", ""))
    out = (
        raw_text.replace("{first_name}", fname)
        .replace("{username}", uname)
        .replace("{user_id}", uid)
    )
    return out, None


def _strip_custom_emoji_entities(entities):
    if not entities:
        return None
    kept = [e for e in entities if not isinstance(e, MessageEntityCustomEmoji)]
    return kept if kept else None


def _utf16_to_py_entities(text, entities):
    """Ensure entity offsets/lengths match Python str indexing when needed."""
    if not text or not entities:
        return entities
    # Build map from UTF-16 code unit index -> Python str char index
    u16_to_py = {0: 0}
    u16_idx = 0
    for py_idx, ch in enumerate(text):
        u16_idx += 2 if ord(ch) > 0xFFFF else 1
        u16_to_py[u16_idx] = py_idx + 1

    fixed = []
    for e in entities:
        off = getattr(e, "offset", 0)
        ln = getattr(e, "length", 0)
        py_off = u16_to_py.get(off, off)
        py_end = u16_to_py.get(off + ln, py_off + ln)
        py_len = max(0, py_end - py_off)
        try:
            ne = type(e)(offset=py_off, length=py_len)
            if isinstance(e, MessageEntityCustomEmoji):
                ne = MessageEntityCustomEmoji(offset=py_off, length=py_len, document_id=e.document_id)
            elif isinstance(e, MessageEntityTextUrl):
                ne = MessageEntityTextUrl(offset=py_off, length=py_len, url=e.url)
            elif isinstance(e, MessageEntityPre):
                ne = MessageEntityPre(offset=py_off, length=py_len, language=getattr(e, "language", ""))
            fixed.append(ne)
        except Exception:
            fixed.append(e)
    return fixed


async def _resolve_send_target(client, target_id, item=None):
    if isinstance(target_id, InputUser):
        return target_id
    uid = target_id
    ahash = None
    if item is not None and not isinstance(item, int):
        uid = getattr(item, "id", target_id)
        ahash = getattr(item, "access_hash", None)
    try:
        return await client.get_input_entity(uid)
    except Exception:
        if ahash:
            return InputUser(user_id=int(uid), access_hash=int(ahash))
        return target_id


async def _send_text_safe(client, peer, msg_body, entities):
    msg_body, entities = _process_font_prefixes(msg_body, entities)
    attempts = []
    if entities:
        attempts.append(entities)
        converted = _utf16_to_py_entities(msg_body, entities)
        if converted and converted != entities:
            attempts.append(converted)
        no_ce = _strip_custom_emoji_entities(entities)
        if no_ce:
            attempts.append(no_ce)
    attempts.append(None)

    last_err = None
    for idx, ents in enumerate(attempts):
        try:
            await client.send_message(peer, msg_body, formatting_entities=ents)
            return True
        except FloodWaitError:
            raise
        except Exception as e:
            last_err = e
            continue
    if last_err:
        raise last_err
    return False


async def send_user_payload(client, target_id, mode, content, photo, entities, saved_msg=None, link_chat=None, link_id=None, item=None):
    peer = await _resolve_send_target(client, target_id, item=item)
    msg_body = (content or "").strip() or DEFAULT_FWD

    if mode == "saved":
        if not saved_msg:
            try:
                msgs = await client.get_messages("me", limit=1)
                saved_msg = msgs[0] if msgs else None
            except Exception:
                saved_msg = None
        if saved_msg:
            try:
                await client.forward_messages(peer, saved_msg)
                return True
            except Exception:
                txt_fallback = (getattr(saved_msg, "message", None) or msg_body).strip() or DEFAULT_FWD
                p_body, p_ents = _personalize_text_and_entities(txt_fallback, entities, item)
                return await _send_text_safe(client, peer, p_body, p_ents)
        p_body, p_ents = _personalize_text_and_entities(msg_body, entities, item)
        return await _send_text_safe(client, peer, p_body, p_ents)

    elif mode == "link" and link_chat and link_id:
        try:
            src_peer = int(link_chat) if str(link_chat).lstrip("-").isdigit() else link_chat
            await client.forward_messages(peer, int(link_id), from_peer=src_peer)
            return True
        except Exception:
            p_body, p_ents = _personalize_text_and_entities(msg_body, entities, item)
            return await _send_text_safe(client, peer, p_body, p_ents)

    elif mode == "photo" and photo:
        photo_list = []
        if isinstance(photo, str) and photo.strip().startswith("["):
            try:
                parsed = json.loads(photo)
                photo_list = [p for p in parsed if p and os.path.exists(p)]
            except Exception:
                photo_list = []
        elif isinstance(photo, list):
            photo_list = [p for p in photo if p and os.path.exists(p)]
        elif os.path.exists(photo):
            photo_list = [photo]

        cap_body, cap_ents = _personalize_text_and_entities(content or "", entities, item)
        cap_body, cap_ents = _process_font_prefixes(cap_body, cap_ents)
        if photo_list:
            cap_attempts = []
            if cap_ents:
                cap_attempts.append(cap_ents)
                conv_cap = _utf16_to_py_entities(cap_body, cap_ents)
                if conv_cap and conv_cap != cap_ents:
                    cap_attempts.append(conv_cap)
                no_ce_cap = _strip_custom_emoji_entities(cap_ents)
                if no_ce_cap:
                    cap_attempts.append(no_ce_cap)
            cap_attempts.append(None)

            # Send in batches of up to 10 per album if unlimited (>10) photos attached
            chunks = [photo_list[i:i + 10] for i in range(0, len(photo_list), 10)]
            last_p_err = None
            sent_any = False
            for idx_c, chunk in enumerate(chunks):
                file_arg = chunk[0] if len(chunk) == 1 else chunk
                cur_cap = cap_body if idx_c == 0 else ""
                cur_attempts = cap_attempts if idx_c == 0 else [None]
                chunk_ok = False
                for c_ents in cur_attempts:
                    try:
                        await client.send_file(
                            peer,
                            file=file_arg,
                            caption=cur_cap,
                            formatting_entities=c_ents,
                        )
                        chunk_ok = True
                        sent_any = True
                        break
                    except FloodWaitError:
                        raise
                    except Exception as e:
                        last_p_err = e
                        continue
                if not chunk_ok and idx_c == 0 and cap_body.strip():
                    sent_any = await _send_text_safe(client, peer, cap_body, cap_ents)
            if sent_any:
                return True
            if last_p_err:
                raise last_p_err
            return False
        if cap_body.strip():
            return await _send_text_safe(client, peer, cap_body, cap_ents)
        return False

    else:
        p_body, p_ents = _personalize_text_and_entities(msg_body, entities, item)
        return await _send_text_safe(client, peer, p_body, p_ents)


def get_fwd_count_buttons():
    return [
        [
            c_btn(b_text("50 DMs", icon_emoji_id="5447410659077661506"), callback_data="fwd_cnt_50", style="blue", icon_emoji_id="5447410659077661506"),
            c_btn(b_text("100 DMs", icon_emoji_id="5447410659077661506"), callback_data="fwd_cnt_100", style="blue", icon_emoji_id="5447410659077661506"),
        ],
        [
            c_btn(b_text("199 DMs", icon_emoji_id="5445284980978621387"), callback_data="fwd_cnt_199", style="green", icon_emoji_id="5445284980978621387"),
            c_btn(b_text("500 DMs", icon_emoji_id="5445284980978621387"), callback_data="fwd_cnt_500", style="green", icon_emoji_id="5445284980978621387"),
        ],
        [
            c_btn(b_text("Custom DMs Count", icon_emoji_id="5427009714745517609"), callback_data="fwd_cnt_custom", style="green", icon_emoji_id="5427009714745517609"),
        ],
        [
            c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517"),
        ],
    ]


async def forward_all_dms_worker(user_id, target_limit: int):
    add_log(user_id, f"DMs Forwarding Started (Limit: {target_limit})")
    u = get_user(user_id)
    accs = get_accounts(user_id)
    if not accs:
        return await send_panel(
            user_id,
            f"{E_CROSS} <b>{b_text('Koi Account Hosted Nahi Hai!')}</b>",
            [[c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )

    total_forwarded = 0
    failed_count = 0
    seen_targets = set()
    fwd_ents = deserialize_entities(u["fwd_msg_entities"])
    fwd_delay = get_fwd_delay()
    prog_msg_id = None
    try:
        p_res = await send_panel(
            user_id,
            f"{E_ROCKET} <b>{b_text('LIVE DM FORWARDING PROGRESS')}</b> {E_FIRE}\n\n"
            f"<blockquote>"
            f"{E_STAR} <b>{b_text('Target DMs')}:</b> <code>{target_limit}</code>\n"
            f"{E_CHECK} <b>{b_text('Sent So Far')}:</b> <code>0 / {target_limit}</code>\n"
            f"{E_BELL} <b>{b_text('Speed Delay')}:</b> <code>{fwd_delay}s</code>"
            f"</blockquote>",
        )
        if p_res and p_res.get("ok"):
            prog_msg_id = p_res.get("result", {}).get("message_id")
    except Exception:
        pass

    for acc_id, phone, session_str in accs:
        if total_forwarded >= target_limit:
            break
        client = await ensure_account_client(user_id, acc_id, phone, session_str)
        if not client:
            add_log(user_id, f"Client unavailable: {phone}")
            continue
        try:
            saved_msg = None
            link_chat, link_id = None, None
            cur_mode = u["fwd_msg_mode"]
            cur_text = u["fwd_msg_text"] or DEFAULT_FWD
            if cur_mode == "saved":
                try:
                    msgs = await client.get_messages("me", limit=1)
                    saved_msg = msgs[0] if msgs else None
                except Exception:
                    saved_msg = None
            elif cur_mode == "link" and "|" in cur_text:
                parts = cur_text.split("|", 1)
                if parts[1].strip().isdigit():
                    link_chat, link_id = parts[0].strip(), int(parts[1].strip())
                else:
                    cur_mode = "text"

            async for dialog in client.iter_dialogs():
                if total_forwarded >= target_limit:
                    break
                ent = getattr(dialog, "entity", None)
                if dialog.is_user and ent and not getattr(ent, "bot", False) and not getattr(ent, "is_self", False):
                    if dialog.id in seen_targets:
                        continue
                    seen_targets.add(dialog.id)
                    try:
                        ok = await send_user_payload(
                            client,
                            dialog.id,
                            cur_mode,
                            cur_text,
                            u["fwd_msg_photo"],
                            fwd_ents,
                            saved_msg,
                            link_chat,
                            link_id,
                            item=ent,
                        )
                        if ok:
                            total_forwarded += 1
                            cursor.execute(
                                "UPDATE users SET total_forwarded_count = COALESCE(total_forwarded_count, 0) + 1 WHERE user_id = ?",
                                (user_id,),
                            )
                            conn.commit()
                            if prog_msg_id and (total_forwarded % 5 == 0 or total_forwarded == target_limit):
                                try:
                                    await edit_menu(
                                        user_id,
                                        prog_msg_id,
                                        f"{E_ROCKET} <b>{b_text('LIVE DM FORWARDING PROGRESS')}</b> {E_FIRE}\n\n"
                                        f"<blockquote>"
                                        f"{E_STAR} <b>{b_text('Target DMs')}:</b> <code>{target_limit}</code>\n"
                                        f"{E_CHECK} <b>{b_text('Sent So Far')}:</b> <code>{total_forwarded} / {target_limit}</code>\n"
                                        f"{E_CROSS} <b>{b_text('Failed')}:</b> <code>{failed_count}</code>\n"
                                        f"{E_BELL} <b>{b_text('Speed Delay')}:</b> <code>{fwd_delay}s</code>"
                                        f"</blockquote>",
                                        None,
                                    )
                                except Exception:
                                    pass
                        if fwd_delay > 0:
                            await asyncio.sleep(fwd_delay)
                    except FloodWaitError as e:
                        add_log(user_id, f"Fwd Flood {e.seconds}s")
                        await asyncio.sleep(e.seconds + 1)
                    except Exception as e:
                        failed_count += 1
                        add_log(user_id, f"DM err: {str(e)[:24]}")
        except Exception as e:
            add_log(user_id, f"DM Fwd Err ({phone}): {str(e)[:24]}")

    add_log(user_id, f"Sent to {total_forwarded} DMs")
    try:
        await send_panel(
            user_id,
            f"{E_CHECK} <b>{b_text('Forward To DMs Completed')}</b> {E_SPARK}\n\n"
            f"<blockquote>"
            f"{E_ROCKET} <b>{b_text('Sent To')}:</b> <code>{total_forwarded}</code> / <code>{target_limit}</code>\n"
            f"{E_CROSS} <b>{b_text('Failed')}:</b> <code>{failed_count}</code>\n"
            f"{E_BELL} <b>{b_text('Forward Speed')}:</b> <code>{fwd_delay}s</code>"
            f"</blockquote>",
            [[c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="green")]],
        )
    except Exception:
        pass


async def ads_worker(user_id):
    add_log(user_id, "Shadow Ads Loop Started")
    try:
        while True:
            u = get_user(user_id)
            if u["status"] == 0:
                break
            if not has_premium(user_id):
                conn.execute("UPDATE users SET status = 0 WHERE user_id = ?", (user_id,))
                conn.commit()
                add_log(user_id, "Premium Expired! Ads Stopped.")
                break

            accs = get_accounts(user_id)
            if not accs:
                conn.execute("UPDATE users SET status = 0 WHERE user_id = ?", (user_id,))
                conn.commit()
                break

            for acc_id, phone, session_str in accs:
                u = get_user(user_id)
                if u["status"] == 0 or not has_premium(user_id):
                    break

                client = await ensure_account_client(user_id, acc_id, phone, session_str)
                if not client:
                    continue

                try:
                    saved_msg = None
                    link_chat, link_id = None, None
                    ad_ents = deserialize_entities(u["ad_entities"])
                    cur_ad_mode = u["ad_mode"]

                    if cur_ad_mode == "saved":
                        msgs = await client.get_messages("me", limit=1)
                        saved_msg = msgs[0] if msgs else None
                    elif cur_ad_mode == "link":
                        if "|" in str(u["ad_content"] or ""):
                            parts = str(u["ad_content"]).split("|", 1)
                            if parts[1].strip().isdigit():
                                link_chat, link_id = parts[0].strip(), int(parts[1].strip())
                            else:
                                cur_ad_mode = "text"
                        else:
                            cur_ad_mode = "text"

                    sent = 0
                    async for dialog in client.iter_dialogs():
                        if dialog.is_group:
                            try:
                                ok = await send_user_payload(
                                    client,
                                    dialog.id,
                                    cur_ad_mode,
                                    u["ad_content"],
                                    u["ad_photo"],
                                    ad_ents,
                                    saved_msg,
                                    link_chat,
                                    link_id,
                                )
                                if ok:
                                    sent += 1
                                _gc_d = get_gc_delay()
                                if _gc_d > 0:
                                    await asyncio.sleep(_gc_d)
                            except FloodWaitError as e:
                                await asyncio.sleep(e.seconds + 1)
                            except Exception:
                                pass

                    add_log(user_id, f"{phone}: Sent to {sent} GCs")
                except Exception as e:
                    add_log(user_id, f"{phone}: {str(e)[:20]}")

            u = get_user(user_id)
            if u["status"] == 0:
                break
            await asyncio.sleep(max(10, int(u["interval"] or 300)))
    finally:
        running_ads_tasks.pop(user_id, None)


def get_otp_keypad():
    ic = "5427009714745517609"
    return [
        [c_btn(b_text("1", icon_emoji_id="5447410659077661506"), "kp_1", icon_emoji_id=ic, style="blue"), c_btn(b_text("2", icon_emoji_id="5447410659077661506"), "kp_2", icon_emoji_id=ic, style="blue"), c_btn(b_text("3", icon_emoji_id="5447410659077661506"), "kp_3", icon_emoji_id=ic, style="blue")],
        [c_btn(b_text("4", icon_emoji_id="5447410659077661506"), "kp_4", style="blue"), c_btn(b_text("5", icon_emoji_id="5447410659077661506"), "kp_5", style="blue"), c_btn(b_text("6", icon_emoji_id="5447410659077661506"), "kp_6", style="blue")],
        [c_btn(b_text("7", icon_emoji_id="5447410659077661506"), "kp_7", style="blue"), c_btn(b_text("8", icon_emoji_id="5447410659077661506"), "kp_8", style="blue"), c_btn(b_text("9", icon_emoji_id="5447410659077661506"), "kp_9", style="blue")],
        [c_btn(b_text("Clear", icon_emoji_id="5447410659077661506"), "kp_del", style="red"), c_btn(b_text("0", icon_emoji_id="5447410659077661506"), "kp_0", style="blue"), c_btn(b_text("Submit", icon_emoji_id="5206607081334906820"), "kp_submit", style="green")],
        [c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), "back_home", style="red")],
    ]


def format_otp_screen(phone, otp_val):
    bot_name = get_bot_display_name()
    masked = " ".join(list(otp_val)) if otp_val else "— — — — —"
    return (
        f"{E_CROWN} <b>{b_text(bot_name)} — {b_text('OTP PANEL')}</b> {E_LOCK}\n\n"
        f"<blockquote>"
        f"{E_ROBOT} <b>{b_text('Phone')}:</b> <code>{phone}</code>\n"
        f"{E_SHIELD} <b>{b_text('OTP')}:</b> <code>{masked}</code>\n\n"
        f"{E_SPARK} {b_text('Tap keypad below to enter OTP')}"
        f"</blockquote>"
    )


def _save_user_account(user_id, phone, session_str):
    """Persist a userbot session while deduplicating existing entries for the same phone."""
    conn.execute("DELETE FROM accounts WHERE user_id = ? AND phone = ?", (user_id, phone))
    conn.execute("INSERT INTO accounts (user_id, phone, session_str) VALUES (?, ?, ?)", (user_id, phone, session_str))
    conn.commit()


async def complete_otp_login(chat_id, user_id, msg_id=None):
    state = user_states.get(user_id)
    if not state or state.get("step") != "wait_otp":
        return
    otp = state.get("otp_buffer", "").strip()
    if len(otp) < 5:
        return
    client, phone = state["client"], state["phone"]
    back_btn = [[c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="blue")]]
    try:
        await client.sign_in(phone=phone, code=otp, phone_code_hash=state["hash"])
        sess = client.session.save()
        await client.disconnect()
        _save_user_account(user_id, phone, sess)
        user_states.pop(user_id, None)
        await sync_autoreply_clients(user_id)
        txt = f"{E_CHECK} <b>{b_text('Account Hosted Successfully')}:</b> <code>{phone}</code>"
        if msg_id:
            await edit_menu(chat_id, msg_id, txt, back_btn)
        else:
            await send_panel(chat_id, txt, back_btn)
    except SessionPasswordNeededError:
        user_states[user_id]["step"] = "wait_2fa"
        txt = f"{E_DIAM} <b>{b_text('2FA Detected! Send Your 2FA Password:')}</b>"
        if msg_id:
            await edit_menu(chat_id, msg_id, txt, back_btn)
        else:
            await send_panel(chat_id, txt, back_btn)
    except PhoneCodeInvalidError:
        user_states[user_id]["otp_buffer"] = ""
        txt = f"{E_CROSS} <b>{b_text('Galat OTP! Dubara sahi 5-digit OTP dalein:')}</b>"
        if msg_id:
            await edit_menu(chat_id, msg_id, format_otp_screen(phone, "") + f"\n\n{txt}", get_otp_keypad())
        else:
            await send_panel(chat_id, txt, get_otp_keypad())
    except Exception as e:
        await client.disconnect()
        user_states.pop(user_id, None)
        txt = f"{E_CROSS} <b>{b_text('OTP Failed')}:</b> <code>{html.escape(str(e))}</code>"
        if msg_id:
            await edit_menu(chat_id, msg_id, txt, back_btn)
        else:
            await send_panel(chat_id, txt, back_btn)


def get_premium_menu_data(user_id):
    u = get_user(user_id)
    bot_name = get_bot_display_name()
    prem_str = get_premium_status_text(user_id)
    bal_str = f"♾️ {b_text('Unlimited')}" if is_admin(user_id) else f"₹{u['balance']:.2f}"
    txt = (
        f"{E_DIAM} <b>{b_text(bot_name)} — {b_text('VIP PREMIUM PLANS')}</b> {E_CROWN}\n\n"
        f"<blockquote>"
        f"{E_COIN} <b>{b_text('Wallet')}:</b> <code>{bal_str}</code>\n"
        f"{E_CROWN} <b>{b_text('Status')}:</b> {prem_str}\n\n"
        f"{E_STAR} <b>3 Days Plan</b> — <code>₹10</code>\n"
        f"{E_FIRE} <b>7 Days Plan</b> — <code>₹20</code>\n"
        f"{E_DIAM} <b>15 Days Plan</b> — <code>₹35</code>\n"
        f"{E_CROWN} <b>30 Days Plan</b> — <code>₹60</code>"
        f"</blockquote>"
    )
    btns = [
        [c_btn(b_text("3 Days Plan — UPI QR ₹10", icon_emoji_id="5328150786046175119"), callback_data="qr_buy_3d", style="green", icon_emoji_id="5328150786046175119")],
        [c_btn(b_text("7 Days Plan — UPI QR ₹20", icon_emoji_id="5424972470023104089"), callback_data="qr_buy_7d", style="blue", icon_emoji_id="5424972470023104089")],
        [c_btn(b_text("15 Days Plan — UPI QR ₹35", icon_emoji_id="5427009714745517609"), callback_data="qr_buy_15d", style="blue", icon_emoji_id="5427009714745517609")],
        [c_btn(b_text("30 Days Plan — UPI QR ₹60", icon_emoji_id="5368324170671202286"), callback_data="qr_buy_30d", style="green", icon_emoji_id="5368324170671202286")],
        [c_btn(b_text("7 Days From Wallet ₹20", icon_emoji_id="5427009714745517609"), callback_data="buy_7d", style="blue", icon_emoji_id="5427009714745517609"),
         c_btn(b_text("30 Days From Wallet ₹60", icon_emoji_id="5368324170671202286"), callback_data="buy_30d", style="blue", icon_emoji_id="5368324170671202286")],
        [c_btn(b_text("Redeem Promo Code", icon_emoji_id="5397782960512444700"), callback_data="redeem_promo", style="green", icon_emoji_id="5397782960512444700")],
        [c_btn(b_text("Back To Main Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red", icon_emoji_id="5341715473882955310")],
    ]
    return txt, btns


def get_admin_panel_data():
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM accounts")
    total_accs = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM deposits WHERE status = 'pending'")
    pending_deposits = cursor.fetchone()[0]
    running = sum(1 for t in running_ads_tasks.values() if not t.done())

    fs_enabled = get_setting("force_sub_enabled", "0")
    fs_count = len(get_force_channels())
    fs_status_str = f"{b_text('ON')} ({fs_count} Channels)" if fs_enabled == "1" else f"{b_text('OFF')} ({fs_count} Saved)"
    bot_name = get_bot_display_name()
    dash_photo = b_text("Custom Set") if get_setting("dashboard_photo", "") else b_text("Default")

    upi_now = get_upi_id()
    upi_nm = get_upi_name()
    support_now = get_support_user()
    jr_delay = get_jr_delay()
    jr_free = get_jr_free_limit()
    ref_bonus = get_referral_bonus()
    txt = (
        f"{E_ADMIN} <b>{b_text(bot_name)} — {b_text('ADMIN PANEL')}</b> {E_SHIELD}\n\n"
        f"<blockquote>"
        f"{E_CROWN} <b>{b_text('Bot Name')}:</b> <code>{bot_name}</code>\n"
        f"{E_STAR} <b>{b_text('Dash Photo')}:</b> <code>{dash_photo}</code>\n"
        f"{E_COIN} <b>{b_text('UPI ID')}:</b> <code>{upi_now}</code>\n"
        f"{E_USER} <b>{b_text('UPI Name')}:</b> <code>{upi_nm}</code>\n"
        f"{E_CHAT} <b>{b_text('Support')}:</b> <code>{support_now}</code>\n"
        f"{E_GIFT} <b>{b_text('Refer Bonus')}:</b> <code>₹{ref_bonus} + {REFERRAL_VIP_DAYS:g}d VIP</code>\n"
        f"{E_ROCKET} <b>{b_text('Forward Speed')}:</b> <code>{get_fwd_delay()}s</code>\n"
        f"{E_FIRE} <b>{b_text('GC Message Speed')}:</b> <code>{get_gc_delay()}s</code>\n"
        f"{E_ROCKET} <b>{b_text('JR Speed')}:</b> <code>{jr_delay:.6f}s</code>\n"
        f"{E_DIAM} <b>{b_text('JR Limit')}:</b> <code>{jr_free}</code>\n"
        f"{E_GIFT} <b>{b_text('New User Free')}:</b> <code>{get_new_user_free_days():g}d VIP</code>\n"
        f"{E_SPARK} <b>{b_text('Mystery Box')}:</b> <code>{get_mystery_reward_days():g}d + ₹{get_mystery_reward_cash():g} ({get_mystery_daily_limit()}/day)</code>\n"
        f"{E_USER} <b>{b_text('Total Users')}:</b> <code>{total_users}</code>\n"
        f"{E_ROBOT} <b>{b_text('Hosted Accs')}:</b> <code>{total_accs}</code>\n"
        f"{E_CART} <b>{b_text('Pending Dep')}:</b> <code>{pending_deposits}</code>\n"
        f"{E_BELL} <b>{b_text('Force Sub')}:</b> <code>{fs_status_str}</code>\n"
        f"{E_FIRE} <b>{b_text('Active Ads')}:</b> <code>{running}</code>\n"
        f"{E_SHIELD} <b>{b_text('Isolated DB')}:</b> <code>{DB_FILE}</code>"
        f"</blockquote>"
    )
    btns = [
        [c_btn(b_text(f"Deposit Requests ({pending_deposits})"), callback_data="admin_deposit_requests", style="green" if pending_deposits > 0 else "blue", icon_emoji_id="5397782960512444700")],
        [c_btn(b_text("Set Bot Name", icon_emoji_id="5447410659077661506"), callback_data="adm_set_bot_name", style="blue", icon_emoji_id="5368324170671202286"), c_btn(b_text("Set Dash Photo", icon_emoji_id="5447410659077661506"), callback_data="adm_set_dash_photo", style="blue", icon_emoji_id="5427009714745517609")],
        [c_btn(b_text("New Users Free Limit", icon_emoji_id="5397782960512444700"), callback_data="adm_set_new_user_free", style="green", icon_emoji_id="5397782960512444700"), c_btn(b_text("Mystery Box Control", icon_emoji_id="5397782960512444700"), callback_data="adm_mystery_menu", style="green", icon_emoji_id="5447410659077661506")],
        [c_btn(b_text("Edit UPI ID", icon_emoji_id="5447410659077661506"), callback_data="adm_set_upi_id", style="blue"), c_btn(b_text("Edit UPI Name", icon_emoji_id="5447410659077661506"), callback_data="adm_set_upi_name", style="blue")],
        [c_btn(b_text("Edit Support", icon_emoji_id="5447410659077661506"), callback_data="adm_set_support", style="blue"), c_btn(b_text("Edit Refer Bonus", icon_emoji_id="5397782960512444700"), callback_data="adm_set_ref_bonus", style="blue")],
        [c_btn(b_text("Force Sub", icon_emoji_id="5447410659077661506"), callback_data="adm_force_sub_menu", style="blue"), c_btn(b_text("Check User", icon_emoji_id="5447410659077661506"), callback_data="adm_check_user", style="blue")],
        [c_btn(b_text("Add Funds", icon_emoji_id="5447410659077661506"), callback_data="adm_add_bal", style="green"), c_btn(b_text("Remove Funds", icon_emoji_id="5210952531676504517"), callback_data="adm_rem_bal", style="red")],
        [c_btn(b_text("Give Premium", icon_emoji_id="5210952531676504517"), callback_data="adm_give_prem", style="green"), c_btn(b_text("Remove Premium", icon_emoji_id="5210952531676504517"), callback_data="adm_rem_prem", style="red")],
        [c_btn(b_text("Create Promo", icon_emoji_id="5397782960512444700"), callback_data="adm_create_promo", style="blue"), c_btn(b_text("View Promos", icon_emoji_id="5397782960512444700"), callback_data="adm_list_promos", style="blue")],
        [c_btn(b_text("Broadcast", icon_emoji_id="5447410659077661506"), callback_data="adm_broadcast", style="blue"), c_btn(b_text("Stop All Ads", icon_emoji_id="5210952531676504517"), callback_data="admin_stop_all", style="red")],
        [c_btn(b_text("Forward Speed", icon_emoji_id="5445284980978621387"), callback_data="adm_fwd_speed", style="green"), c_btn(b_text("GC Message Speed", icon_emoji_id="5424972470023104089"), callback_data="adm_gc_speed", style="green")],
        [c_btn(b_text("JR Speed", icon_emoji_id="5447410659077661506"), callback_data="adm_jr_speed", style="blue"), c_btn(b_text("JR Limit", icon_emoji_id="5447410659077661506"), callback_data="adm_jr_free_limit", style="blue")],
        [c_btn(b_text("Promo", icon_emoji_id="5445284980978621387"), callback_data="adm_promo_menu", style="green", icon_emoji_id="5445284980978621387"), c_btn(b_text("Backup DB", icon_emoji_id="5373098009640836781"), callback_data="admin_backup_db", style="blue", icon_emoji_id="5373098009640836781")],
        [c_btn(b_text("Resync Clients", icon_emoji_id="5447410659077661506"), callback_data="admin_resync", style="green")],
        [c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")],
    ]
    return txt, btns


def get_force_sub_admin_menu():
    enabled = get_setting("force_sub_enabled", "0")
    channels = get_force_channels()
    status_icon = b_text("Enabled") if enabled == "1" else b_text("Disabled")

    if channels:
        ch_lines = "\n".join([f"  {i}. <code>{c[1]}</code> → {c[2]}" for i, c in enumerate(channels, 1)])
    else:
        ch_lines = f"  {b_text('No force channels added yet.')}"

    txt = (
        f"{E_BELL} <b>{b_text('UNLIMITED FORCE JOIN CHANNELS')}</b> {E_CROWN}\n\n"
        f"<blockquote>"
        f"• <b>{b_text('Status')}:</b> {status_icon}\n"
        f"• <b>{b_text('Total Channels')}:</b> <code>{len(channels)} (Unlimited)</code>\n\n"
        f"<b>{b_text('Active Force Channels')}:</b>\n{ch_lines}"
        f"</blockquote>"
    )
    toggle_btn_text = b_text("Turn OFF Force Join") if enabled == "1" else b_text("Turn ON Force Join")
    btns = [
        [c_btn(toggle_btn_text, callback_data="adm_toggle_forcesub", style="red" if enabled == "1" else "green", icon_emoji_id="5206607081334906820")],
        [
            c_btn(b_text("+ Add Force Channel"), callback_data="adm_add_fs_channel", style="green", icon_emoji_id="5447410659077661506"),
            c_btn(b_text("Remove Channel"), callback_data="adm_del_fs_list", style="red", icon_emoji_id="5210952531676504517"),
        ],
        [c_btn(b_text("Clear All Channels"), callback_data="adm_clear_fs_all", style="red", icon_emoji_id="5210952531676504517")],
        [c_btn(b_text("Back To Admin Panel"), callback_data="admin_panel", style="blue", icon_emoji_id="5341715473882955310")],
    ]
    return txt, btns


# ================= JOIN REQUEST DM & ACCEPT =================
async def ensure_account_client_jr(user_id, acc_id, phone, session_str):
    key = f"{user_id}:{acc_id}"
    if key in active_userbot_clients:
        cl = active_userbot_clients[key]
        if cl.is_connected():
            return cl
    try:
        cl = TelegramClient(StringSession(session_str), API_ID, API_HASH)
        await cl.connect()
        if not await cl.is_user_authorized():
            await cl.disconnect()
            return None
        active_userbot_clients[key] = cl
        return cl
    except Exception:
        return None


async def jr_count_pending(client, entity):
    """Get real pending join-request count. Prefer API `count` field (true total)."""
    try:
        peer = await client.get_input_entity(entity)
        try:
            res = await client(
                GetChatInviteImportersRequest(
                    peer=peer,
                    offset_date=None,
                    offset_user=InputUserEmpty(),
                    limit=1,
                    requested=True,
                    q="",
                )
            )
        except TypeError:
            res = await client(
                GetChatInviteImportersRequest(
                    peer=peer,
                    offset_date=None,
                    offset_user=None,
                    limit=1,
                    requested=True,
                    q="",
                )
            )

        api_count = getattr(res, "count", None)
        if api_count is not None and int(api_count) > 0:
            return int(api_count)

        total = 0
        offset_user = InputUserEmpty()
        offset_date = None
        for _ in range(500):
            try:
                res = await client(
                    GetChatInviteImportersRequest(
                        peer=peer,
                        offset_date=offset_date,
                        offset_user=offset_user,
                        limit=100,
                        requested=True,
                        q="",
                    )
                )
            except TypeError:
                res = await client(
                    GetChatInviteImportersRequest(
                        peer=peer,
                        offset_date=offset_date,
                        offset_user=None,
                        limit=100,
                        requested=True,
                        q="",
                    )
                )
            imps = list(getattr(res, "importers", []) or [])
            if not imps:
                break
            total += len(imps)
            api_count = getattr(res, "count", None)
            if api_count is not None and total >= int(api_count):
                return int(api_count)
            umap = {u.id: u for u in (getattr(res, "users", []) or [])}
            last = imps[-1]
            last_uid = getattr(last, "user_id", None)
            last_user = umap.get(last_uid)
            if last_user is not None:
                offset_user = InputUser(user_id=last_user.id, access_hash=getattr(last_user, "access_hash", 0) or 0)
            else:
                try:
                    offset_user = await client.get_input_entity(last_uid)
                except Exception:
                    break
            offset_date = getattr(last, "date", None)
            await asyncio.sleep(0.02)
        return total
    except Exception as e:
        add_log(0, f"jr_count: {e}")
        return 0


async def jr_fetch_pending(client, chat_id, limit=2000, exclude_ids=None):
    """Fetch pending join-request users cleanly beyond 199 using proper cursor pagination."""
    users = []
    seen = set(exclude_ids or ())
    try:
        peer = await client.get_input_entity(chat_id)
        offset_user = InputUserEmpty()
        offset_date = None
        for _ in range(500):
            if len(users) >= limit:
                break
            try:
                res = await client(
                    GetChatInviteImportersRequest(
                        peer=peer,
                        offset_date=offset_date,
                        offset_user=offset_user,
                        limit=100,
                        requested=True,
                        q="",
                    )
                )
            except TypeError:
                res = await client(
                    GetChatInviteImportersRequest(
                        peer=peer,
                        offset_date=offset_date,
                        offset_user=None,
                        limit=100,
                        requested=True,
                        q="",
                    )
                )
            imps = list(getattr(res, "importers", []) or [])
            if not imps:
                break
            umap = {u.id: u for u in (getattr(res, "users", []) or [])}
            added_in_page = 0
            for imp in imps:
                uid = getattr(imp, "user_id", None)
                if not uid or uid in seen:
                    continue
                seen.add(uid)
                users.append(umap.get(uid) or uid)
                added_in_page += 1
                if len(users) >= limit:
                    break

            last = imps[-1]
            last_uid = getattr(last, "user_id", None)
            last_date = getattr(last, "date", None)
            last_user = umap.get(last_uid)
            if last_user is not None:
                new_offset_user = InputUser(user_id=last_user.id, access_hash=getattr(last_user, "access_hash", 0) or 0)
            else:
                try:
                    new_offset_user = await client.get_input_entity(last_uid)
                except Exception:
                    break

            if last_date == offset_date and added_in_page == 0:
                break

            offset_user = new_offset_user
            offset_date = last_date
            await asyncio.sleep(0.02)
    except Exception as e:
        add_log(0, f"jr_fetch: {e}")
    return users[:limit]


def jr_filter_users(users, mode):
    out = []
    for u in users:
        if isinstance(u, int):
            if mode in ("all", "non_premium"):
                out.append(u)
            continue
        if getattr(u, "bot", False) or getattr(u, "is_self", False):
            continue
        prem = bool(getattr(u, "premium", False))
        st = getattr(u, "status", None)
        if mode == "premium" and not prem:
            continue
        if mode == "non_premium" and prem:
            continue
        if mode == "online" and not isinstance(st, UserStatusOnline):
            continue
        if mode == "recent" and not isinstance(st, (UserStatusOnline, UserStatusRecently)):
            continue
        if mode == "active" and not isinstance(st, (UserStatusOnline, UserStatusRecently, UserStatusLastWeek)):
            continue
        out.append(u)
    return out


def jr_analyze_users(users):
    total = len(users)
    prem = online = recent = non_prem = 0
    for u in users:
        if isinstance(u, int):
            non_prem += 1
            continue
        if getattr(u, "bot", False):
            continue
        is_p = bool(getattr(u, "premium", False))
        if is_p:
            prem += 1
        else:
            non_prem += 1
        st = getattr(u, "status", None)
        if isinstance(st, UserStatusOnline):
            online += 1
            recent += 1
        elif isinstance(st, UserStatusRecently):
            recent += 1
    return {"total": total, "premium": prem, "online": online, "recent": recent, "non_premium": non_prem}


async def jr_resolve_target(user_id, link_or_user):
    accs = get_accounts(user_id)
    if not accs:
        return None, "Pehle account add karo!"
    last_err = None
    pref_aid = (jr_campaigns.get(user_id) or {}).get("preferred_acc_id")
    ordered_accs = sorted(accs, key=lambda x: 0 if x[0] == pref_aid else 1)
    for aid, phone, sess in ordered_accs:
        client = await ensure_account_client_jr(user_id, aid, phone, sess)
        if not client:
            continue
        raw = (link_or_user or "").strip()
        try:
            if raw.startswith("t.me/") and not raw.startswith("http"):
                raw = "https://" + raw
            ent = await client.get_entity(raw)
            title = getattr(ent, "title", None) or str(getattr(ent, "id", raw))
            pending = await jr_count_pending(client, ent)
            camp = jr_campaigns.setdefault(user_id, {})
            max_allowed = 100000 if has_premium(user_id) else 0
            camp.update({
                "acc_id": aid,
                "chat_id": ent.id,
                "title": title,
                "pending": pending,
                "entity": ent,
                "status": "idle",
                "sent": 0,
                "limit": min(max(int(pending or 0), 1), max_allowed) if max_allowed else 0,
                "filter": "all",
                "paused": False,
                "stop": False,
            })
            return camp, None
        except Exception as e:
            last_err = str(e)[:120]
    return None, last_err or "Channel open fail"


def get_jr_limit_buttons():
    return [
        [
            c_btn(b_text("50 Users", icon_emoji_id="5447410659077661506"), callback_data="jr_set_lim_50", style="blue", icon_emoji_id="5447410659077661506"),
            c_btn(b_text("100 Users", icon_emoji_id="5447410659077661506"), callback_data="jr_set_lim_100", style="blue", icon_emoji_id="5447410659077661506"),
        ],
        [
            c_btn(b_text("500 Users", icon_emoji_id="5445284980978621387"), callback_data="jr_set_lim_500", style="green", icon_emoji_id="5445284980978621387"),
            c_btn(b_text("1000 Users", icon_emoji_id="5445284980978621387"), callback_data="jr_set_lim_1000", style="green", icon_emoji_id="5445284980978621387"),
        ],
        [
            c_btn(b_text("All Pending Users", icon_emoji_id="5368324170671202286"), callback_data="jr_set_lim_all", style="green", icon_emoji_id="5368324170671202286"),
            c_btn(b_text("Custom Members", icon_emoji_id="5427009714745517609"), callback_data="jr_set_lim_custom", style="blue", icon_emoji_id="5427009714745517609"),
        ],
        [
            c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517"),
        ],
    ]


def get_jr_filter_buttons():
    return [
        [
            c_btn(b_text("All Users", icon_emoji_id="5447410659077661506"), callback_data="jr_pick_filter_all", style="blue", icon_emoji_id="5447410659077661506"),
            c_btn(b_text("Premium Users", icon_emoji_id="5427009714745517609"), callback_data="jr_pick_filter_premium", style="green", icon_emoji_id="5427009714745517609"),
        ],
        [
            c_btn(b_text("Recently Online", icon_emoji_id="5328150786046175119"), callback_data="jr_pick_filter_recent", style="blue", icon_emoji_id="5328150786046175119"),
            c_btn(b_text("Currently Online", icon_emoji_id="5445284980978621387"), callback_data="jr_pick_filter_online", style="green", icon_emoji_id="5445284980978621387"),
        ],
        [
            c_btn(b_text("Non-Premium Users", icon_emoji_id="5373097803499402835"), callback_data="jr_pick_filter_non_premium", style="blue", icon_emoji_id="5373097803499402835"),
            c_btn(b_text("Active This Week", icon_emoji_id="5424972470023104089"), callback_data="jr_pick_filter_active", style="blue", icon_emoji_id="5424972470023104089"),
        ],
        [
            c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517"),
        ],
    ]


def get_jr_live_buttons(auto_accept=False):
    aa_lbl = "Auto-Accept: ON" if auto_accept else "Auto-Accept: OFF"
    return [
        [
            c_btn(b_text("Check Live DMs", icon_emoji_id="5328150786046175119"), callback_data="jr_check", style="blue", icon_emoji_id="5328150786046175119"),
            c_btn(b_text("Stop Campaign", icon_emoji_id="5210952531676504517"), callback_data="jr_stop", style="red", icon_emoji_id="5210952531676504517"),
        ],
        [
            c_btn(b_text("Pause", icon_emoji_id="5454182070156794055"), callback_data="jr_pause", style="blue", icon_emoji_id="5454182070156794055"),
            c_btn(b_text("Resume", icon_emoji_id="5206607081334906820"), callback_data="jr_resume", style="green", icon_emoji_id="5206607081334906820"),
        ],
        [
            c_btn(b_text(aa_lbl, icon_emoji_id="5206607081334906820"), callback_data="jr_toggle_autoaccept", style="green" if auto_accept else "blue", icon_emoji_id="5206607081334906820"),
            c_btn(b_text("Restart", icon_emoji_id="5445284980978621387"), callback_data="jr_restart", style="green", icon_emoji_id="5445284980978621387"),
        ],
        [
            c_btn(b_text("Join Request Menu", icon_emoji_id="5445284980978621387"), callback_data="jr_panel", style="blue", icon_emoji_id="5445284980978621387"),
            c_btn(b_text("Dashboard", icon_emoji_id="5206607081334906820"), callback_data="back_home", style="green", icon_emoji_id="5206607081334906820"),
        ],
    ]


def _render_jr_personalized_text(raw_text, item):
    if not raw_text:
        return raw_text
    if isinstance(item, int):
        fname = "Friend"
        uname = f"user_{item}"
        uid = str(item)
    else:
        fname = (getattr(item, "first_name", None) or "Friend").strip()
        uname = f"@{item.username}" if getattr(item, "username", None) else fname
        uid = str(getattr(item, "id", ""))
    return (
        raw_text.replace("{first_name}", fname)
        .replace("{username}", uname)
        .replace("{user_id}", uid)
    )


async def jr_campaign_worker(user_id):
    """Multi-round Join Request DM campaign with live DM counter, personalization & auto-accept."""
    camp = jr_campaigns.get(user_id)
    if not camp:
        return
    u = get_user(user_id)
    jr_mode = u.get("jr_msg_mode") or "text"
    text = (u.get("jr_reply_text") or "").strip()
    jr_photo = u.get("jr_msg_photo")
    if jr_mode != "saved" and not text and not jr_photo:
        add_log(user_id, "JR: message not set")
        camp["status"] = "idle"
        try:
            await send_panel(
                user_id,
                f"{E_CROSS} {E_CHAT} <b>{b_text('Pehle Join Request Message set karo!')}</b>",
                [[c_btn(b_text("Set Message", icon_emoji_id="5447410659077661506"), callback_data="jr_set_text", style="blue")]],
            )
        except Exception:
            pass
        return
    ents = deserialize_entities(u.get("jr_entities") or "[]")
    accs = get_accounts(user_id)
    if not accs:
        camp["status"] = "idle"
        return
    # Build pool of all connected hosted account clients so JR requests can send from hosted accounts
    hosted_clients = []
    primary_client = None
    for a_id, a_phone, a_sess in accs:
        cl_tmp = await ensure_account_client_jr(user_id, a_id, a_phone, a_sess)
        if cl_tmp:
            hosted_clients.append((a_phone, cl_tmp))
            if a_id == camp.get("acc_id"):
                primary_client = cl_tmp
    if not hosted_clients:
        camp["status"] = "idle"
        return
    if primary_client is None:
        primary_client = hosted_clients[0][1]
    client = primary_client

    if not has_premium(user_id):
        camp["status"] = "idle"
        try:
            await send_panel(user_id, f"{E_LOCK} <b>PREMIUM ONLY</b> — Join Request sirf Premium users ke liye.", [[c_btn(b_text("Buy Premium", icon_emoji_id="5427009714745517609"), callback_data="premium_menu", style="green")]])
        except Exception:
            pass
        return

    saved_msg = None
    link_chat, link_id = None, None
    if jr_mode == "saved":
        try:
            msgs = await client.get_messages("me", limit=1)
            saved_msg = msgs[0] if msgs else None
        except Exception:
            saved_msg = None
    elif jr_mode == "link" and "|" in text:
        parts = text.split("|", 1)
        if parts[1].strip().isdigit():
            link_chat, link_id = parts[0].strip(), int(parts[1].strip())
        else:
            jr_mode = "text"

    limit = int(camp.get("limit") or 1000)
    if limit < 1:
        limit = 1000
    mode = camp.get("filter") or "all"
    camp["status"] = "running"
    camp["stop"] = False
    camp["sent"] = 0
    camp["failed"] = 0
    camp["privacy"] = 0
    camp["spam"] = 0
    camp["scanned"] = 0
    camp["accepted"] = 0
    delay = get_jr_delay()
    add_log(user_id, f"Join Request start limit={limit} filter={mode} mode={jr_mode}")

    peer = None
    try:
        peer = await client.get_input_entity(camp["chat_id"])
    except Exception:
        peer = None

    ok_c = fail_c = privacy_c = spam_c = accepted_c = 0
    scanned = 0
    already_done = set()
    max_rounds = 100
    round_no = 0

    for r_no in range(1, max_rounds + 1):
        round_no = r_no
        if camp.get("stop") or camp.get("sent", 0) >= limit:
            break

        remaining = limit - camp.get("sent", 0)
        batch = await jr_fetch_pending(
            client,
            camp["chat_id"],
            limit=min(1000, remaining + 150),
            exclude_ids=already_done,
        )
        if not batch:
            add_log(user_id, f"JR round {round_no}: no more pending")
            break

        targets = jr_filter_users(batch, mode)
        targets = [t for t in targets if (t if isinstance(t, int) else getattr(t, "id", None)) not in already_done]
        targets = targets[:remaining]

        if not targets:
            add_log(user_id, f"JR round {round_no}: no matching targets left")
            break

        camp["pending"] = max(int(camp.get("pending") or 0), len(already_done) + len(batch))
        add_log(user_id, f"JR round {round_no}: targets={len(targets)} sent={camp.get('sent',0)}")

        for item in targets:
            if camp.get("stop"):
                break
            while camp.get("paused") and not camp.get("stop"):
                await asyncio.sleep(0.05)
            if camp.get("sent", 0) >= limit:
                break

            uid = item if isinstance(item, int) else getattr(item, "id", None)
            if not uid or uid in already_done:
                continue
            already_done.add(uid)
            scanned += 1
            camp["scanned"] = scanned

            try:
                if not isinstance(item, int) and getattr(item, "access_hash", None):
                    target = InputUser(user_id=uid, access_hash=item.access_hash)
                else:
                    try:
                        target = await client.get_input_entity(uid)
                    except Exception:
                        target = uid
                send_cl = hosted_clients[scanned % len(hosted_clients)][1] if len(hosted_clients) > 1 else client
                try:
                    await send_user_payload(
                        send_cl,
                        target,
                        jr_mode,
                        text,
                        jr_photo,
                        ents,
                        saved_msg=saved_msg,
                        link_chat=link_chat,
                        link_id=link_id,
                        item=item,
                    )
                except Exception:
                    if send_cl is not client:
                        await send_user_payload(
                            client,
                            target,
                            jr_mode,
                            text,
                            jr_photo,
                            ents,
                            saved_msg=saved_msg,
                            link_chat=link_chat,
                            link_id=link_id,
                            item=item,
                        )
                    else:
                        raise
                camp["sent"] = camp.get("sent", 0) + 1
                ok_c += 1
                cursor.execute(
                    "UPDATE users SET total_forwarded_count = COALESCE(total_forwarded_count, 0) + 1 WHERE user_id = ?",
                    (user_id,),
                )
                conn.commit()

                if camp.get("auto_accept") and peer is not None:
                    accept_target = None
                    if isinstance(target, InputUser):
                        accept_target = target
                    elif isinstance(target, InputPeerUser) or hasattr(target, "access_hash"):
                        accept_target = InputUser(
                            user_id=getattr(target, "user_id", uid),
                            access_hash=getattr(target, "access_hash", 0) or 0,
                        )
                    if accept_target is not None:
                        try:
                            await client(HideChatJoinRequestRequest(peer=peer, user_id=accept_target, approved=True))
                            accepted_c += 1
                            camp["accepted"] = accepted_c
                        except Exception:
                            pass

                # Live status update every 5 DMs
                live_mid = camp.get("live_msg_id")
                if live_mid and (ok_c % 5 == 0 or ok_c == limit):
                    try:
                        await edit_menu(
                            user_id,
                            live_mid,
                            f"{E_ROCKET} <b>{b_text('JOIN REQUEST LIVE DMS TRACKER')}</b> {E_FIRE}\n\n"
                            f"<blockquote>"
                            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{camp.get('title', 'Target')}</code>\n"
                            f"{E_GEAR} <b>{b_text('Filter')}:</b> <code>{mode.upper()}</code>\n"
                            f"{E_CHECK} <b>{b_text('DMs Sent')}:</b> <code>{ok_c} / {limit}</code>\n"
                            f"{E_USER} <b>{b_text('Scanned')}:</b> <code>{scanned}</code> | <b>{b_text('Pending')}:</b> <code>{camp.get('pending', '—')}</code>\n"
                            f"{E_LOCK} <b>{b_text('Privacy')}:</b> <code>{privacy_c}</code> | {E_CROSS} <b>{b_text('Failed')}:</b> <code>{fail_c + spam_c}</code>\n"
                            f"{E_STAR} <b>{b_text('Auto-Accept')}:</b> <code>{'ON (' + str(accepted_c) + ')' if camp.get('auto_accept') else 'OFF'}</code>"
                            f"</blockquote>",
                            get_jr_live_buttons(bool(camp.get("auto_accept"))),
                        )
                    except Exception:
                        pass

                if delay > 0:
                    await asyncio.sleep(delay)
            except FloodWaitError as e:
                add_log(user_id, f"JR Flood {e.seconds}s")
                await asyncio.sleep(e.seconds + 1)
            except Exception as e:
                err = str(e).lower()
                if "privacy" in err or "user_privacy" in err:
                    privacy_c += 1
                    camp["privacy"] = privacy_c
                elif "spam" in err or "peer_flood" in err:
                    spam_c += 1
                    camp["spam"] = spam_c
                else:
                    fail_c += 1
                    camp["failed"] = fail_c
                add_log(user_id, f"JR fail: {str(e)[:40]}")

        if camp.get("sent", 0) < limit and not camp.get("stop"):
            await asyncio.sleep(0.4)

    camp["status"] = "done" if not camp.get("stop") else "stopped"
    try:
        await send_panel(
            user_id,
            f"{E_CHECK} <b>{b_text('JOIN REQUEST TASK REPORT')}</b> {E_SPARK}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{camp.get('title', 'Target')}</code>\n"
            f"{E_USER} <b>{b_text('Filter')}:</b> <code>{mode.upper()}</code>\n"
            f"{E_ROCKET} <b>{b_text('Total DMs Sent')}:</b> <code>{ok_c} / {limit}</code>\n"
            f"{E_STAR} <b>{b_text('Total Scanned')}:</b> <code>{scanned}</code>\n"
            f"{E_CHECK} <b>{b_text('Auto-Accepted')}:</b> <code>{accepted_c}</code>\n"
            f"{E_LOCK} <b>{b_text('Privacy Blocked')}:</b> <code>{privacy_c}</code>\n"
            f"{E_WARN} <b>{b_text('Spam Restricted')}:</b> <code>{spam_c}</code>\n"
            f"{E_CROSS} <b>{b_text('Other Failed')}:</b> <code>{fail_c}</code>"
            f"</blockquote>",
            [
                [c_btn(b_text("Restart Campaign", icon_emoji_id="5445284980978621387"), callback_data="jr_restart", style="green", icon_emoji_id="5445284980978621387")],
                [c_btn(b_text("Join Request Menu", icon_emoji_id="5445284980978621387"), callback_data="jr_panel", style="blue", icon_emoji_id="5445284980978621387"), c_btn(b_text("Dashboard", icon_emoji_id="5206607081334906820"), callback_data="back_home", style="green", icon_emoji_id="5206607081334906820")],
            ],
        )
    except Exception:
        pass



admin_promo_tasks = {}
admin_promo_stop_flags = {}


async def _send_join_or_request_from_client(client, target_raw: str):
    """Send join request or join channel/chat from a hosted Telethon client.
    Properly treats InviteRequestSentError (approval-required channel) as SUCCESS!
    """
    from telethon.tl.functions.channels import JoinChannelRequest
    from telethon.tl.functions.messages import ImportChatInviteRequest, CheckChatInviteRequest
    from telethon.errors import InviteRequestSentError, UserAlreadyParticipantError

    raw = (target_raw or "").strip()
    if not raw:
        raise ValueError("Empty link")

    # Private invite link: https://t.me/+Hash or t.me/+Hash or joinchat/Hash
    m_priv = re.search(r"(?:t\.me/|telegram\.me/)(?:\+|joinchat/)([A-Za-z0-9_-]+)", raw)
    if m_priv:
        inv_hash = m_priv.group(1)
        try:
            await client(ImportChatInviteRequest(hash=inv_hash))
            return "joined"
        except InviteRequestSentError:
            # Telegram raises InviteRequestSentError when join request is successfully submitted!
            return "request_sent"
        except UserAlreadyParticipantError:
            return "already_joined"

    # Public username or t.me/username or chat id
    peer_ref = raw
    if peer_ref.startswith("t.me/") and not peer_ref.startswith("http"):
        peer_ref = "https://" + peer_ref
    m_pub = re.match(r"^https?://(?:t\.me|telegram\.me)/([A-Za-z0-9_]+)(?:/\d+)?$", peer_ref)
    if m_pub:
        peer_ref = m_pub.group(1)
    elif peer_ref.lstrip("-").isdigit():
        peer_ref = int(peer_ref)

    entity = await client.get_entity(peer_ref)
    try:
        await client(JoinChannelRequest(channel=entity))
        return "joined"
    except InviteRequestSentError:
        return "request_sent"
    except UserAlreadyParticipantError:
        return "already_joined"


async def admin_promo_request_worker(admin_chat_id: int, admin_user_id: int, link: str, req_count: int, delay_minutes: float):
    cursor.execute("SELECT id, user_id, phone, session_str FROM accounts ORDER BY id ASC")
    all_accs = cursor.fetchall()
    if not all_accs:
        return await send_panel(
            admin_chat_id,
            f"{E_CROSS} <b>{b_text('Koi Hosted Account Nahi Hai!')}</b>",
            [[c_btn(b_text("Back To Admin Panel"), callback_data="admin_panel", style="red", icon_emoji_id="5210952531676504517")]],
        )

    admin_promo_stop_flags[admin_user_id] = False
    sent_ok = 0
    sent_fail = 0
    already_cnt = 0
    attempted = 0
    last_err_msg = ""
    delay_sec = max(0.0, float(delay_minutes) * 60.0)
    stop_kb = [[c_btn(b_text("Stop Promo Requests"), callback_data="adm_stop_promo", style="red", icon_emoji_id="5210952531676504517")]]

    prog_res = await send_panel(
        admin_chat_id,
        f"{E_ROCKET} <b>{b_text('ADMIN PROMO REQUESTS STARTED')}</b> {E_FIRE}\n\n"
        f"<blockquote>"
        f"• <b>{b_text('Link')}:</b> <code>{link}</code>\n"
        f"• <b>{b_text('Target Requests')}:</b> <code>{req_count}</code>\n"
        f"• <b>{b_text('Available Accounts')}:</b> <code>{len(all_accs)}</code>\n"
        f"• <b>{b_text('Delay Per Request')}:</b> <code>{delay_minutes:g} {b_text('Min')} ({delay_sec:g}s)</code>\n"
        f"• <b>{b_text('Progress')}:</b> <code>0 / {req_count}</code>"
        f"</blockquote>",
        stop_kb,
    )
    prog_mid = prog_res.get("result", {}).get("message_id") if prog_res and prog_res.get("ok") else None

    for idx_acc, (acc_id, acc_uid, phone, session_str) in enumerate(all_accs):
        if admin_promo_stop_flags.get(admin_user_id) or sent_ok >= req_count:
            break
        attempted += 1
        client = await ensure_account_client(acc_uid, acc_id, phone, session_str)
        if not client:
            sent_fail += 1
            last_err_msg = f"{phone}: Session expired/offline"
            continue
        try:
            res_status = await _send_join_or_request_from_client(client, link)
            if res_status == "already_joined":
                already_cnt += 1
                sent_ok += 1
            else:
                sent_ok += 1
            add_log(admin_user_id, f"Promo {res_status}: {phone}")
            if prog_mid:
                try:
                    await edit_menu(
                        admin_chat_id,
                        prog_mid,
                        f"{E_ROCKET} <b>{b_text('ADMIN PROMO REQUESTS LIVE')}</b> {E_FIRE}\n\n"
                        f"<blockquote>"
                        f"• <b>{b_text('Link')}:</b> <code>{link}</code>\n"
                        f"• <b>{b_text('Sent')}:</b> <code>{sent_ok} / {req_count}</code>\n"
                        f"• <b>{b_text('Failed')}:</b> <code>{sent_fail}</code>\n"
                        f"• <b>{b_text('Last Account')}:</b> <code>{phone}</code>\n"
                        f"• <b>{b_text('Delay')}:</b> <code>{delay_minutes:g} {b_text('Min')}</code>"
                        f"</blockquote>",
                        stop_kb,
                    )
                except Exception:
                    pass
            if sent_ok < req_count and idx_acc < len(all_accs) - 1 and delay_sec > 0:
                # Sleep in 1s chunks so Stop button responds immediately
                slept = 0.0
                while slept < delay_sec and not admin_promo_stop_flags.get(admin_user_id):
                    step_s = min(1.0, delay_sec - slept)
                    await asyncio.sleep(step_s)
                    slept += step_s
        except FloodWaitError as e:
            sent_fail += 1
            last_err_msg = f"FloodWait {e.seconds}s ({phone})"
            add_log(admin_user_id, last_err_msg)
            await asyncio.sleep(min(e.seconds, 10))
        except Exception as e:
            sent_fail += 1
            last_err_msg = f"{type(e).__name__}: {str(e)[:45]}"
            add_log(admin_user_id, f"Promo Err ({phone}): {last_err_msg}")

    stopped_flag = bool(admin_promo_stop_flags.get(admin_user_id))
    header_lbl = b_text("ADMIN PROMO REQUESTS STOPPED") if stopped_flag else b_text("ADMIN PROMO REQUESTS COMPLETED")
    err_line = f"\n• <b>{b_text('Last Note')}:</b> <code>{last_err_msg}</code>" if last_err_msg else ""
    already_line = f"\n• <b>{b_text('Already Member')}:</b> <code>{already_cnt}</code>" if already_cnt else ""

    await send_panel(
        admin_chat_id,
        f"{E_CHECK} <b>{header_lbl}</b> {E_SPARK}\n\n"
        f"<blockquote>"
        f"• <b>{b_text('Link')}:</b> <code>{link}</code>\n"
        f"• <b>{b_text('Requests Sent')}:</b> <code>{sent_ok} / {req_count}</code>\n"
        f"• <b>{b_text('Failed')}:</b> <code>{sent_fail}</code>{already_line}\n"
        f"• <b>{b_text('Hosted Accounts Used')}:</b> <code>{attempted} / {len(all_accs)}</code>\n"
        f"• <b>{b_text('Delay Used')}:</b> <code>{delay_minutes:g} {b_text('Min')}</code>{err_line}"
        f"</blockquote>",
        [[c_btn(b_text("Back To Admin Panel"), callback_data="admin_panel", style="green", icon_emoji_id="5206607081334906820")]],
    )


async def jr_accept_worker(user_id, link_or_user, accept_limit: int):
    accs = get_accounts(user_id)
    if not accs:
        return await send_panel(user_id, f"{E_CROSS} <b>{b_text('Pehle account add karo!')}</b>", [[c_btn(b_text("Dashboard", icon_emoji_id="5447410659077661506"), callback_data="back_home", style="blue")]])

    for aid, phone, sess in accs:
        client = await ensure_account_client_jr(user_id, aid, phone, sess)
        if not client:
            continue
        try:
            raw = (link_or_user or "").strip()
            if raw.startswith("t.me/") and not raw.startswith("http"):
                raw = "https://" + raw
            ent = await client.get_entity(raw)
            peer = await client.get_input_entity(ent)
            pending_users = await jr_fetch_pending(client, ent.id, limit=max(accept_limit, 2000))
            accepted = 0
            failed = 0
            for item in pending_users[:accept_limit]:
                uid = item if isinstance(item, int) else getattr(item, "id", None)
                if not uid:
                    continue
                try:
                    if not isinstance(item, int) and getattr(item, "access_hash", None):
                        in_user = InputUser(user_id=uid, access_hash=item.access_hash)
                    else:
                        in_user = await client.get_input_entity(uid)
                    await client(HideChatJoinRequestRequest(peer=peer, user_id=in_user, approved=True))
                    accepted += 1
                    await asyncio.sleep(max(get_jr_delay(), 0.02))
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 1)
                except Exception:
                    failed += 1
            add_log(user_id, f"Accepted {accepted} Join Reqs")
            return await send_panel(
                user_id,
                f"{E_CHECK} <b>{b_text('Join Requests Accepted')}</b> {E_SPARK}\n\n"
                f"<blockquote>"
                f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{getattr(ent, 'title', ent.id)}</code>\n"
                f"{E_CHECK} <b>{b_text('Accepted')}:</b> <code>{accepted}</code>\n"
                f"{E_CROSS} <b>{b_text('Failed')}:</b> <code>{failed}</code>"
                f"</blockquote>",
                [[c_btn(b_text("Dashboard", icon_emoji_id="5447410659077661506"), callback_data="back_home", style="green")]],
            )
        except Exception as e:
            add_log(user_id, f"Accept err: {str(e)[:30]}")

    return await send_panel(user_id, f"{E_CROSS} <b>{b_text('Channel open ya requests accept karne mein error aaya.')}</b>", [[c_btn(b_text("Dashboard", icon_emoji_id="5447410659077661506"), callback_data="back_home", style="red")]])


# ================= BOT HANDLERS =================
async def _apply_referral_reward(user_id, ref_id, sender_obj=None):
    if not ref_id or ref_id == user_id:
        return
    try:
        ref_id = int(ref_id)
    except (TypeError, ValueError):
        return
    if ref_id == user_id:
        return
    ref_row = conn.execute("SELECT user_id FROM users WHERE user_id = ?", (ref_id,)).fetchone()
    if not ref_row:
        return
    u_row = conn.execute("SELECT referred_by FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if u_row and u_row[0]:
        return
    bonus = get_referral_bonus()
    new_exp_ts = add_premium_days(ref_id, REFERRAL_VIP_DAYS)
    new_exp_str = datetime.fromtimestamp(new_exp_ts).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE users SET referred_by = ? WHERE user_id = ?", (ref_id, user_id))
    conn.execute(
        "UPDATE users SET balance = balance + ?, referrals_count = referrals_count + 1 WHERE user_id = ?",
        (bonus, ref_id),
    )
    conn.commit()
    await sync_autoreply_clients(ref_id)
    raw_name = (
        f"{getattr(sender_obj, 'first_name', '') or ''} {getattr(sender_obj, 'last_name', '') or ''}".strip()
        or f"User {user_id}"
    )
    ref_name = html.escape(raw_name)
    try:
        await send_panel(
            ref_id,
            f"🎉 <b>{b_text('REFERRAL REWARD UNLOCKED')}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"<b>{b_text('New User')}:</b> {ref_name}\n"
            f"🎁 <b>{b_text('Bonus')}:</b> +{REFERRAL_VIP_DAYS:g} {b_text('Din (24 Hours) Free VIP Access Added')}\n"
            f"💰 <b>{b_text('Wallet Bonus')}:</b> +₹{bonus:.0f}\n"
            f"🕒 <b>{b_text('New Expiry')}:</b> <code>{new_exp_str}</code>\n"
            f"━━━━━━━━━━━━━━━━━━━━",
        )
    except Exception:
        pass


@bot.on(events.NewMessage(pattern=r"^/help$"))
async def help_cmd(event):
    if not event.is_private or not event.sender_id:
        return
    support = get_support_user()
    clean_sup = str(support or "").replace("@", "").strip()
    row_btns = []
    if clean_sup:
        row_btns.append(c_btn(b_text("Support", icon_emoji_id="5447410659077661506"), url=f"https://t.me/{clean_sup}", style="blue"))
    row_btns.append(c_btn(b_text("Dashboard", icon_emoji_id="5447410659077661506"), callback_data="back_home", style="green"))
    await send_panel(
        event.chat_id,
        f"{E_SPARK} <b>{b_text('HELP & SUPPORT')}</b>\n\n"
        f"<blockquote>"
        f"{E_CHAT} <b>{b_text('Support')}:</b> <code>{html.escape(str(support or ''))}</code>\n"
        f"{E_ROCKET} <b>/start</b> — {b_text('Open Dashboard')}"
        f"</blockquote>",
        [row_btns],
    )


@bot.on(events.NewMessage(pattern=r"^/start(?:\s+(.*))?$"))
async def start_cmd(event):
    if not event.is_private or not event.sender_id:
        return
    try:
        user_id = event.sender_id
        arg = (event.pattern_match.group(1) or "").strip()

        missing_chs = await get_missing_force_channels(user_id)
        if missing_chs:
            txt = (
                f"{E_WARN} <b>{b_text('ACCESS RESTRICTED')}</b>\n\n"
                f"<blockquote><b>{b_text('Bot use karne ke liye niche diye gaye sabhi channels join karein, phir Verify & Continue dabayein:')}</b></blockquote>"
            )
            return await send_panel(event.chat_id, txt, get_force_sub_markup(missing_chs))

        cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
        is_new_user = cursor.fetchone() is None
        get_user(user_id)

        pending_ref = None
        if is_new_user and arg.startswith("ref_"):
            try:
                cand_ref = int(arg.replace("ref_", "", 1).strip())
                if cand_ref != user_id:
                    pending_ref = cand_ref
            except ValueError:
                pending_ref = None

        if is_new_user and not is_admin(user_id):
            return await send_human_verification_captcha(event.chat_id, user_id, attempt_no=1, pending_ref=pending_ref)

        if is_new_user:
            free_d = get_new_user_free_days()
            if free_d > 0:
                exp_ts = add_premium_days(user_id, free_d)
                exp_str = datetime.fromtimestamp(exp_ts).strftime("%Y-%m-%d %H:%M:%S")
                try:
                    await send_panel(
                        event.chat_id,
                        f"{E_GIFT} <b>{b_text('WELCOME FREE TRIAL UNLOCKED!')}</b> {E_SPARK}\n\n"
                        f"<blockquote>"
                        f"{E_CROWN} <b>{b_text('Free VIP Access')}:</b> <code>+{free_d:g} {b_text('Days')}</code>\n"
                        f"{E_BELL} <b>{b_text('Valid Until')}:</b> <code>{exp_str}</code>"
                        f"</blockquote>",
                    )
                except Exception:
                    pass

        if is_new_user and pending_ref:
            try:
                await _apply_referral_reward(user_id, pending_ref, await event.get_sender())
            except Exception:
                pass

        user_states.pop(user_id, None)
        try:
            await sync_autoreply_clients(user_id)
        except Exception as e:
            print("sync on start:", e)

        await send_dashboard_view(event.chat_id, user_id)
    except Exception as e:
        print(f"[/start] ERROR: {type(e).__name__}: {e}")
        try:
            await event.respond(f"Error: {e}\nDobara /start try karo.")
        except Exception:
            pass


@bot.on(events.NewMessage(pattern=r"^/claimadmin$"))
async def claimadmin_cmd(event):
    if not event.is_private or not event.sender_id:
        return
    user_id = event.sender_id
    cursor.execute("SELECT COUNT(*) FROM users WHERE is_admin_db = 1")
    db_admins = cursor.fetchone()[0]
    if is_admin(user_id) or db_admins == 0:
        get_user(user_id)
        cursor.execute("UPDATE users SET is_admin_db = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        if user_id not in ADMIN_IDS:
            ADMIN_IDS.append(user_id)
        return await event.reply(f"{E_CROWN} <b>{b_text('Admin Access Granted')}</b>")
    await event.reply("Admin already claimed!")


@bot.on(events.CallbackQuery)
async def cb_handler(event):
    global BOT_USERNAME
    user_id = event.sender_id
    if not user_id:
        return
    chat_id = event.chat_id
    msg_id = event.message_id
    data = event.data.decode("utf-8")

    if data == "vcap_refresh":
        st = user_states.get(user_id) or {}
        att = int(st.get("attempt_no") or 1) + 1
        pending_ref = st.get("pending_ref")
        await event.answer("New Emoji Generated!")
        return await send_human_verification_captcha(chat_id, user_id, attempt_no=att, pending_ref=pending_ref)

    elif data.startswith("vcap_"):
        picked = data.replace("vcap_", "", 1)
        st = user_states.get(user_id) or {}
        expected = st.get("target_emoji")
        att = int(st.get("attempt_no") or 1) + 1
        pending_ref = st.get("pending_ref")
        if not expected or picked != expected:
            await event.answer("Galat emoji! Naya emoji aa gaya hai.", alert=True)
            return await send_human_verification_captcha(chat_id, user_id, attempt_no=att, pending_ref=pending_ref)

        cursor.execute("UPDATE users SET is_verified = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        user_states.pop(user_id, None)
        await event.answer("Human Verification Passed!", alert=True)
        free_d = get_new_user_free_days()
        if free_d > 0:
            exp_ts = add_premium_days(user_id, free_d)
            exp_str = datetime.fromtimestamp(exp_ts).strftime("%Y-%m-%d %H:%M:%S")
            try:
                await send_panel(
                    chat_id,
                    f"{E_GIFT} <b>{b_text('WELCOME FREE TRIAL UNLOCKED!')}</b> {E_SPARK}\n\n"
                    f"<blockquote>"
                    f"{E_CROWN} <b>{b_text('Free VIP Access')}:</b> <code>+{free_d:g} {b_text('Days')}</code>\n"
                    f"{E_BELL} <b>{b_text('Valid Until')}:</b> <code>{exp_str}</code>"
                    f"</blockquote>",
                )
            except Exception:
                pass
        if pending_ref:
            try:
                await _apply_referral_reward(user_id, pending_ref, await event.get_sender())
            except Exception:
                pass
        return await send_dashboard_view(chat_id, user_id)

    if data == "check_joined":
        missing_chs = await get_missing_force_channels(user_id)
        if not missing_chs:
            await event.answer("All Channels Verified!", alert=True)
            await send_dashboard_view(chat_id, user_id, msg_id)
        else:
            await event.answer(f"Abhi {len(missing_chs)} channel join karna baaki hai!", alert=True)
            txt = (
                f"{E_WARN} <b>{b_text('JOIN REMAINING CHANNELS')}</b>\n\n"
                f"<blockquote><b>{b_text('Sabhi channels join karke Verify & Continue dabayein:')}</b></blockquote>"
            )
            await edit_menu(chat_id, msg_id, txt, get_force_sub_markup(missing_chs))
        return

    missing_chs = await get_missing_force_channels(user_id)
    if missing_chs:
        await event.answer("Pehle Sabhi Channels Join Karein!", alert=True)
        txt = (
            f"{E_WARN} <b>{b_text('ACCESS RESTRICTED')}</b>\n\n"
            f"<blockquote><b>{b_text('Sabhi channels join karke Verify & Continue dabayein!')}</b></blockquote>"
        )
        return await edit_menu(chat_id, msg_id, txt, get_force_sub_markup(missing_chs))

    if data.startswith("kp_"):
        state = user_states.get(user_id)
        if not state or state.get("step") != "wait_otp":
            return await event.answer("No active OTP session!", alert=True)
        action = data.split("_")[1]
        buf = state.get("otp_buffer", "")
        if action == "del":
            buf = buf[:-1]
            state["otp_buffer"] = buf
            await edit_menu(chat_id, msg_id, format_otp_screen(state["phone"], buf), get_otp_keypad())
            return await event.answer()
        elif action == "submit":
            if len(buf) < 5:
                return await event.answer("Enter 5-digit OTP first!", alert=True)
            await event.answer("Verifying OTP...")
            return await complete_otp_login(chat_id, user_id, msg_id)
        elif action.isdigit():
            if len(buf) < 6:
                buf += action
                state["otp_buffer"] = buf
                await edit_menu(chat_id, msg_id, format_otp_screen(state["phone"], buf), get_otp_keypad())
                if len(buf) == 5:
                    return await complete_otp_login(chat_id, user_id, msg_id)
            return await event.answer()

    if data in ["back_home", "refresh"]:
        user_states.pop(user_id, None)
        await send_dashboard_view(chat_id, user_id, msg_id)
        return await event.answer()

    elif data == "terms_how_to_use":
        terms_txt = (
            f"{E_WARN} <b>{b_text('TERMS & CONDITIONS')}</b> {E_SHIELD}\n\n"
            f"<blockquote>"
            f"{E_LOCK} <b>{b_text('1. ACCOUNT')}</b>\n"
            f"{b_text('Use your account at your own risk.')}\n\n"
            f"{E_CROSS} <b>{b_text('2. ACCOUNT LOGOUT')}</b>\n"
            f"{b_text('We are not responsible for account logout or session loss.')}\n\n"
            f"{E_DIAM} <b>{b_text('3. PREMIUM REFUND')}</b>\n"
            f"{b_text('No Premium refund will be given.')}\n\n"
            f"{E_WARN} <b>{b_text('4. ACCOUNT LIMITATION')}</b>\n"
            f"{b_text('We are not responsible for any account limitation or restriction.')}\n\n"
            f"{E_SHIELD} <b>{b_text('5. ACCOUNT FREEZE / BAN')}</b>\n"
            f"{b_text('We are not responsible if your account gets frozen or banned.')}\n\n"
            f"{E_ROCKET} <b>{b_text('USE AT YOUR OWN RISK')}</b>"
            f"</blockquote>\n\n"
            f"{E_SPARK} <b>{b_text('HOW TO USE ALL BUTTONS')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"{E_DIAM} <b>{b_text('PREMIUM PLANS')}</b>\n"
            f"{b_text('Select 3/7/15/30 Days Plan -> Scan UPI QR -> Pay -> Submit UTR')}\n\n"
            f"{E_GIFT} <b>{b_text('MYSTERY BOX REWARD & PLAY DICE & WIN')}</b>\n"
            f"{b_text('Open Mystery Box or Pick Dice Number (1-6) -> Win Days & Wallet Cash')}\n\n"
            f"{E_USER} <b>{b_text('REFER & EARN MONEY')}</b>\n"
            f"{b_text('Copy Referral Link -> Share With Friends -> Get Days & Wallet Bonus')}\n\n"
            f"{E_ROBOT} <b>{b_text('ADD NEW SESSION / ACCOUNT')}</b>\n"
            f"{b_text('Send Phone (+91...) or Session String -> Enter OTP Keypad -> 2FA (if any)')}\n\n"
            f"{E_ROCKET} <b>{b_text('FORWARD MESSAGE')}</b>\n"
            f"{b_text('Send Message/Photo/Link or Use Saved -> Select Count / Custom -> Start')}\n\n"
            f"{E_FIRE} <b>{b_text('JOIN REQUEST')}</b>\n"
            f"{b_text('Send Channel Link -> Set Message -> Select Users / Custom -> Filter -> Start')}\n\n"
            f"{E_CHECK} <b>{b_text('ACCEPT REQUESTS')}</b>\n"
            f"{b_text('Enter Channel Username/Link & Limit -> Approve Pending Requests')}\n\n"
            f"{E_CART} <b>{b_text('SET GROUP AD MESSAGE & SET ADS INTERVAL')}</b>\n"
            f"{b_text('Set Ad Message -> Choose Preset or Custom Timing (e.g. 60s, 5m, 1h)')}\n\n"
            f"{E_ROCKET} <b>{b_text('START GROUP ADS & STOP GROUP ADS')}</b>\n"
            f"{b_text('Start Group Ads -> Runs 24/7 Loop | Stop Group Ads -> Pause Loop')}\n\n"
            f"{E_GEAR} <b>{b_text('DM AUTO REPLY LOOP & GC AUTO REPLY')}</b>\n"
            f"{b_text('Set DM/GC Reply Text -> Toggle ON/OFF for Auto Replies')}\n\n"
            f"{E_CROSS} <b>{b_text('REMOVE HOSTED SESSION')}</b>\n"
            f"{b_text('Select Hosted Account -> Delete Session Safely')}\n\n"
            f"{E_BELL} <b>{b_text('VIEW ACTIVITY LOGS & REFRESH DASHBOARD')}</b>\n"
            f"{b_text('Check Live Activity Logs -> Refresh Dashboard Stats & Status')}\n\n"
            f"{E_CHAT} <b>{b_text('CONTACT SUPPORT & ADMIN CONTROL PANEL')}</b>\n"
            f"{b_text('Contact Support for Help | Admin Control Panel for Speed, Limits & Users')}"
            f"</blockquote>"
        )
        terms_btns = [
            [
                c_btn(b_text("Premium Plans", icon_emoji_id="5427009714745517609"), callback_data="premium_menu", style="green", icon_emoji_id="5427009714745517609"),
                c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517"),
            ],
        ]
        await edit_menu(chat_id, msg_id, terms_txt, terms_btns)
        return await event.answer()

    elif data == "premium_menu":
        user_states.pop(user_id, None)
        txt, btns = get_premium_menu_data(user_id)
        await edit_menu(chat_id, msg_id, txt, btns)
        return await event.answer()

    elif data.startswith("qr_buy_"):
        plan_key = data.replace("qr_buy_", "")
        plan = PREMIUM_PLANS.get(plan_key, PREMIUM_PLANS["3d"])
        await event.answer("Generating UPI QR...")
        await send_qr_invoice(chat_id, plan["price"], plan_key)
        return

    elif data.startswith("sub_utr_"):
        parts = data.split("_")
        if len(parts) < 4:
            return await event.answer("Invalid payment request!", alert=True)
        plan_key = parts[2]
        try:
            amount = float(parts[3])
        except ValueError:
            return await event.answer("Invalid amount!", alert=True)
        user_states[user_id] = {"step": "wait_deposit_utr", "plan_key": plan_key, "amount": amount}
        await send_panel(
            chat_id,
            f"<b>{b_text('Enter your 12-digit UPI / UTR Reference Number:')}</b>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        return await event.answer()

    elif data.startswith("buy_"):
        plan_key = data.replace("buy_", "")
        plan = PREMIUM_PLANS.get(plan_key)
        if not plan:
            return await event.answer("Invalid Plan!", alert=True)
        u = get_user(user_id)
        if u["balance"] < plan["price"]:
            return await event.answer("Balance kam hai! UPI QR use karein.", alert=True)
        cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (plan["price"], user_id))
        conn.commit()
        add_premium_days(user_id, plan["days"])
        await sync_autoreply_clients(user_id)
        await event.answer(f"{plan['title']} Activated!", alert=True)
        txt, btns = get_premium_menu_data(user_id)
        return await edit_menu(chat_id, msg_id, txt, btns)

    elif data == "jr_accept_ask":
        if not has_premium(user_id):
            return await event.answer("Premium required!", alert=True)
        if not get_accounts(user_id):
            return await event.answer("Pehle session/account add karein!", alert=True)
        user_states[user_id] = {"step": "wait_jr_accept_target"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text('ACCEPT PENDING JOIN REQUESTS')}</b>\n\n"
            f"<blockquote><b>{b_text('Channel link/username aur limit bhejein')}</b> (e.g. <code>@channel 500</code>):</blockquote>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        return await event.answer()

    elif data == "forward_all_dms":
        if not has_premium(user_id):
            return await event.answer("Premium required!", alert=True)
        if not get_accounts(user_id):
            return await event.answer("Pehle Account add karein!", alert=True)
        user_states[user_id] = {"step": "wait_fwd_count"}
        await edit_menu(
            chat_id,
            msg_id,
            f"📤 <b>{b_text('ENTER DMS FORWARD COUNT')}</b>\n\n<blockquote><b>{b_text('Number enter karein')}</b> (e.g. <code>199</code>):</blockquote>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        return await event.answer()

    elif data == "set_fwd_msg":
        if not has_premium(user_id):
            return await event.answer("Premium Plan Required!", alert=True)
        user_states[user_id] = {"step": "wait_fwd_msg", "menu_msg_id": msg_id}
        u_fwd = get_user(user_id)
        has_prev_fwd = bool((u_fwd.get("fwd_msg_text") or "").strip() or (u_fwd.get("fwd_msg_photo") or "").strip())
        fwd_btns = [
            [c_btn(b_text("Use Saved Messages", icon_emoji_id="5206607081334906820"), callback_data="fwd_saved_mode", style="green", icon_emoji_id="5206607081334906820")],
        ]
        if has_prev_fwd:
            fwd_btns.append([c_btn(b_text("Use Previously Saved Message", icon_emoji_id="5465300082628763143"), callback_data="fwd_use_prev_msg", style="blue", icon_emoji_id="5465300082628763143")])
        fwd_btns.append([c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")])
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_ROCKET} <b>{b_text('FORWARD MESSAGE PANEL')}</b> {E_SPARK}\n\n"
            f"<blockquote>"
            f"<b>{b_text('Step 1:')}</b> {b_text('Jo message (Text + Custom Emojis, Photo+Caption, ya Post Link) bhejoge wahi exact save hokar forward hoga.')}\n"
            f"<b>{b_text('Step 2:')}</b> {b_text('Uske baad kitne DMs ko bhejna hai wo select karein.')}"
            f"</blockquote>",
            fwd_btns,
        )
        return await event.answer()

    elif data == "fwd_use_prev_msg":
        if not has_premium(user_id):
            return await event.answer("Premium required!", alert=True)
        user_states[user_id] = {"step": "wait_fwd_count"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text('Previously Saved Message Selected!')}</b>\n\n"
            f"<blockquote><b>{b_text('Step 2: Kitne DMs ko bhejna hai select karein ya Custom button dabayein:')}</b></blockquote>",
            get_fwd_count_buttons(),
        )
        return await event.answer("Using saved message!")

    elif data == "fwd_saved_mode":
        cursor.execute("UPDATE users SET fwd_msg_mode = 'saved', fwd_msg_text = 'SAVED' WHERE user_id = ?", (user_id,))
        conn.commit()
        user_states[user_id] = {"step": "wait_fwd_count"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text('Saved Forward Message Set!')}</b>\n\n"
            f"<blockquote><b>{b_text('Step 2: Kitne numbers / DMs ko bhejna hai?')}</b>\n"
            f"{b_text('Niche count select karein ya custom number type karke bhejein:')}</blockquote>",
            get_fwd_count_buttons(),
        )
        return await event.answer("Saved mode set!")

    elif data == "fwd_cnt_custom":
        if not has_premium(user_id):
            return await event.answer("Premium required!", alert=True)
        if not get_accounts(user_id):
            return await event.answer("Pehle Account add karein!", alert=True)
        user_states[user_id] = {"step": "wait_fwd_count"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_DIAM} <b>{b_text('ENTER CUSTOM DMS COUNT')}</b> {E_SPARK}\n\n"
            f"<blockquote><b>{b_text('Kitne DMs ko forward bhejna hai wo number bhejein')}</b> (e.g. <code>25</code>, <code>150</code>, <code>350</code>, <code>2000</code>):</blockquote>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        return await event.answer()

    elif data.startswith("fwd_cnt_"):
        if not has_premium(user_id):
            return await event.answer("Premium required!", alert=True)
        if not get_accounts(user_id):
            return await event.answer("Pehle Account add karein!", alert=True)
        try:
            cnt_val = int(data.split("_")[2])
            if cnt_val <= 0:
                raise ValueError()
        except (IndexError, ValueError):
            return await event.answer("Invalid DMs count!", alert=True)
        user_states.pop(user_id, None)
        asyncio.create_task(forward_all_dms_worker(user_id, cnt_val))
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_ROCKET} <b>{b_text('Forwarding Started')}</b> (<code>{cnt_val}</code> DMs)",
            [[c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="green")]],
        )
        return await event.answer(f"Sending to {cnt_val} DMs...")

    elif data == "mystery_box":
        u = get_user(user_id)
        now = time.time()
        last_ts = float(u.get("last_mystery_ts") or 0.0)
        used_today = int(u.get("mystery_today_count") or 0)
        if now - last_ts >= 86400:
            used_today = 0
        daily_lim = get_mystery_daily_limit()
        rem_sec = max(0, int(86400 - (now - last_ts))) if used_today >= daily_lim else 0
        rem_h = rem_sec // 3600
        rem_m = (rem_sec % 3600) // 60
        status_line = (
            f"{E_CHECK} <b>{b_text('Available Now!')}</b> (<code>{daily_lim - used_today}/{daily_lim}</code>)"
            if used_today < daily_lim
            else f"{E_LOCK} <b>{b_text('Next Box In')}:</b> <code>{rem_h}h {rem_m}m</code>"
        )
        txt = (
            f"{E_GIFT} <b>{b_text('DAILY MYSTERY BOX')}</b> {E_SPARK}\n\n"
            f"<blockquote>"
            f"{E_CROWN} <b>{b_text('VIP Reward')}:</b> <code>+{get_mystery_reward_days():g} {b_text('Days')}</code>\n"
            f"{E_COIN} <b>{b_text('Cash Reward')}:</b> <code>+₹{get_mystery_reward_cash():g}</code>\n"
            f"{E_BELL} <b>{b_text('Daily Limit')}:</b> <code>{daily_lim} {b_text('per 24h')}</code>\n"
            f"{status_line}"
            f"</blockquote>"
        )
        btns = [
            [c_btn(b_text("Open Mystery Box", icon_emoji_id="5397782960512444700"), callback_data="claim_mystery_box", style="green", icon_emoji_id="5397782960512444700")],
            [c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red", icon_emoji_id="5341715473882955310")],
        ]
        await edit_menu(chat_id, msg_id, txt, btns)
        return await event.answer()

    elif data == "claim_mystery_box":
        u = get_user(user_id)
        now = time.time()
        last_ts = float(u.get("last_mystery_ts") or 0.0)
        used_today = int(u.get("mystery_today_count") or 0)
        if now - last_ts >= 86400:
            used_today = 0
        daily_lim = get_mystery_daily_limit()
        if used_today >= daily_lim:
            rem_sec = max(1, int(86400 - (now - last_ts)))
            return await event.answer(f"Din mein sirf {daily_lim} baar! Next in {rem_sec//3600}h {(rem_sec%3600)//60}m", alert=True)

        rew_days = get_mystery_reward_days()
        rew_cash = get_mystery_reward_cash()
        new_count = used_today + 1
        new_last = now if used_today == 0 else last_ts
        cursor.execute(
            "UPDATE users SET last_mystery_ts = ?, mystery_today_count = ?, balance = balance + ? WHERE user_id = ?",
            (new_last, new_count, rew_cash, user_id),
        )
        conn.commit()
        exp_ts = add_premium_days(user_id, rew_days) if rew_days > 0 else u["premium_until"]
        await sync_autoreply_clients(user_id)
        exp_str = datetime.fromtimestamp(exp_ts).strftime("%Y-%m-%d %H:%M:%S")
        txt = (
            f"🎉 <b>{b_text('MYSTERY BOX UNLOCKED!')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"{E_DIAM} <b>{b_text('VIP Added')}:</b> <code>+{rew_days:g} {b_text('Days')}</code>\n"
            f"{E_COIN} <b>{b_text('Wallet Added')}:</b> <code>+₹{rew_cash:.2f}</code>\n"
            f"{E_BELL} <b>{b_text('New Expiry')}:</b> <code>{exp_str}</code>"
            f"</blockquote>"
        )
        await edit_menu(
            chat_id,
            msg_id,
            txt,
            [[c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="green", icon_emoji_id="5206607081334906820")]],
        )
        return await event.answer("Mystery Box Claimed!", alert=True)

    elif data == "dice_menu":
        u = get_user(user_id)
        now = time.time()
        last_ts = float(u.get("last_dice_ts") or 0.0)
        used = int(u.get("dice_today_count") or 0)
        if now - last_ts >= 86400:
            used = 0
        max_rolls = get_dice_daily_limit()
        rem_rolls = max(0, max_rolls - used)
        txt = (
            f"{E_SPARK} <b>{b_text('DICE CHALLENGE')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"{E_STAR} <b>{b_text('Choose your lucky number (1-6)')}</b>\n"
            f"{E_BELL} <b>{b_text('Rolls remaining in 24h')}:</b> <code>{rem_rolls}/{max_rolls}</code>\n\n"
            f"<i>{b_text('If the dice matches your number, you win random premium days!')}</i>"
            f"</blockquote>"
        )
        btns = [
            [c_btn(b_text("1", icon_emoji_id="5447410659077661506"), callback_data="dice_pick_1", style="blue"), c_btn(b_text("2", icon_emoji_id="5447410659077661506"), callback_data="dice_pick_2", style="blue"), c_btn(b_text("3", icon_emoji_id="5447410659077661506"), callback_data="dice_pick_3", style="blue")],
            [c_btn(b_text("4", icon_emoji_id="5447410659077661506"), callback_data="dice_pick_4", style="blue"), c_btn(b_text("5", icon_emoji_id="5447410659077661506"), callback_data="dice_pick_5", style="blue"), c_btn(b_text("6", icon_emoji_id="5447410659077661506"), callback_data="dice_pick_6", style="blue")],
            [c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red", icon_emoji_id="5341715473882955310")],
        ]
        await edit_menu(chat_id, msg_id, txt, btns)
        return await event.answer()

    elif data.startswith("dice_pick_"):
        import random
        pick = int(data.split("_")[2])
        u = get_user(user_id)
        now = time.time()
        last_ts = float(u.get("last_dice_ts") or 0.0)
        used = int(u.get("dice_today_count") or 0)
        if now - last_ts >= 86400:
            used = 0
        max_rolls = get_dice_daily_limit()
        if used >= max_rolls:
            return await event.answer("24h dice limit complete! Kal try karein.", alert=True)
        new_used = used + 1
        new_last = now if used == 0 else last_ts
        cursor.execute("UPDATE users SET last_dice_ts = ?, dice_today_count = ? WHERE user_id = ?", (new_last, new_used, user_id))
        conn.commit()
        dice_res = await bot_api("sendDice", {"chat_id": chat_id, "emoji": "🎲"})
        rolled = dice_res.get("result", {}).get("dice", {}).get("value") or random.randint(1, 6)
        await asyncio.sleep(2.2)
        if rolled == pick:
            win_days = random.choice([1, 2, 3])
            add_premium_days(user_id, win_days)
            await sync_autoreply_clients(user_id)
            res_txt = f"{E_CHECK} <b>{b_text('JACKPOT!')}</b> Dice: <code>{rolled}</code> | Your Pick: <code>{pick}</code>\n\n{E_CROWN} <b>+{win_days} {b_text('Days VIP Added!')}</b>"
        else:
            res_txt = f"{E_CROSS} <b>{b_text('Missed!')}</b> Dice: <code>{rolled}</code> | Your Pick: <code>{pick}</code>\n\n{E_BELL} {b_text('Rolls left')}: <code>{max_rolls - new_used}/{max_rolls}</code>"
        await send_panel(chat_id, res_txt, [[c_btn(b_text("Play Again", icon_emoji_id="5447410659077661506"), callback_data="dice_menu", style="green"), c_btn(b_text("Dashboard", icon_emoji_id="5447410659077661506"), callback_data="back_home", style="blue")]])
        return await event.answer()

    elif data == "adm_set_new_user_free" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_new_user_free"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_GIFT} <b>{b_text('NEW USERS FREE LIMIT')}</b>\n\n"
            f"<blockquote>"
            f"<b>{b_text('Current Free VIP Days')}:</b> <code>{get_new_user_free_days():g} Days</code>\n\n"
            f"{b_text('Naya number bhejein (e.g. 1, 2, 3 ya 0 off karne ke liye):')}"
            f"</blockquote>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]],
        )
        return await event.answer()

    elif data == "adm_mystery_menu" and is_admin(user_id):
        txt = (
            f"{E_GIFT} <b>{b_text('MYSTERY BOX & DICE CONTROL')}</b> {E_SPARK}\n\n"
            f"<blockquote>"
            f"• <b>{b_text('Mystery Daily Limit')}:</b> <code>{get_mystery_daily_limit()} / 24h</code>\n"
            f"• <b>{b_text('Mystery VIP Reward')}:</b> <code>+{get_mystery_reward_days():g} Days</code>\n"
            f"• <b>{b_text('Mystery Cash Reward')}:</b> <code>+₹{get_mystery_reward_cash():g}</code>\n"
            f"• <b>{b_text('Dice Daily Rolls')}:</b> <code>{get_dice_daily_limit()} / 24h</code>"
            f"</blockquote>"
        )
        btns = [
            [c_btn(b_text("Set Mystery Title", icon_emoji_id="5397782960512444700"), callback_data="adm_set_myst_title", style="blue"), c_btn(b_text("Set Mystery Days", icon_emoji_id="5397782960512444700"), callback_data="adm_set_myst_days", style="green")],
            [c_btn(b_text("Set Mystery Cash", icon_emoji_id="5397782960512444700"), callback_data="adm_set_myst_cash", style="blue"), c_btn(b_text("Set Mystery Limit/Day", icon_emoji_id="5397782960512444700"), callback_data="adm_set_myst_lim", style="blue")],
            [c_btn(b_text("Set Dice Rolls/Day", icon_emoji_id="5447410659077661506"), callback_data="adm_set_dice_lim", style="blue")],
            [c_btn(b_text("Back To Admin", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")],
        ]
        await edit_menu(chat_id, msg_id, txt, btns)
        return await event.answer()

    elif data == "adm_set_myst_title" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_myst_title"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Send Custom Mystery Box Title:')}</b>\n\nCurrent: <code>{get_mystery_box_title()}</code>", [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="adm_mystery_menu", style="red")]])
        return await event.answer()

    elif data == "adm_set_myst_days" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_myst_days"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Send Mystery Box VIP Reward Days (e.g. 1):')}</b>", [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="adm_mystery_menu", style="red")]])
        return await event.answer()

    elif data == "adm_set_myst_cash" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_myst_cash"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Send Mystery Box Cash Reward (e.g. 5):')}</b>", [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="adm_mystery_menu", style="red")]])
        return await event.answer()

    elif data == "adm_set_myst_lim" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_myst_lim"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Send Mystery Box Daily Limit (e.g. 1):')}</b>", [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="adm_mystery_menu", style="red")]])
        return await event.answer()

    elif data == "adm_set_dice_lim" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_dice_lim"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Send Dice Challenge Daily Rolls (e.g. 3):')}</b>", [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="adm_mystery_menu", style="red")]])
        return await event.answer()

    elif data == "adm_set_bot_name" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_bot_name"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('SET BOT CUSTOM NAME')}</b>", [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_set_dash_photo" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_dash_photo"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('SET DASHBOARD PHOTO')}</b>", [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_force_sub_menu":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        user_states.pop(user_id, None)
        txt, btns = get_force_sub_admin_menu()
        await edit_menu(chat_id, msg_id, txt, btns)
        return await event.answer()

    elif data == "adm_toggle_forcesub":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        curr = get_setting("force_sub_enabled", "0")
        new_val = "0" if curr == "1" else "1"
        set_setting("force_sub_enabled", new_val)
        await event.answer("Force Sub Updated!", alert=True)
        txt, btns = get_force_sub_admin_menu()
        return await edit_menu(chat_id, msg_id, txt, btns)

    elif data == "adm_add_fs_channel" or data == "adm_set_fs_channel":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        user_states[user_id] = {"step": "adm_wait_add_fs_channel"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_BELL} <b>{b_text('ADD FORCE JOIN CHANNEL (UNLIMITED)')}</b>\n\n"
            f"<blockquote>"
            f"<b>{b_text('Send Channel Username or Channel ID + Invite Link:')}</b>\n"
            f"• Public: <code>@MyChannel</code>\n"
            f"• Private: <code>-1001234567890 https://t.me/+InviteHash</code>\n\n"
            f"<i>{b_text('Note: Make sure bot is Admin in that channel!')}</i>"
            f"</blockquote>",
            [[c_btn(b_text("Cancel"), callback_data="adm_force_sub_menu", style="red", icon_emoji_id="5210952531676504517")]],
        )
        return await event.answer()

    elif data == "adm_del_fs_list":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        channels = get_force_channels()
        if not channels:
            return await event.answer("No channels to remove!", alert=True)
        rm_btns = [
            [c_btn(b_text(f"Remove: {c[1]}"), callback_data=f"adm_rm_fs_{c[0]}", style="red", icon_emoji_id="5210952531676504517")]
            for c in channels
        ]
        rm_btns.append([c_btn(b_text("Back To Force Join"), callback_data="adm_force_sub_menu", style="blue", icon_emoji_id="5341715473882955310")])
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_WARN} <b>{b_text('SELECT CHANNEL TO REMOVE')}</b>",
            rm_btns,
        )
        return await event.answer()

    elif data.startswith("adm_rm_fs_"):
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        fc_id = int(data.split("_")[3])
        cursor.execute("DELETE FROM force_channels WHERE id = ?", (fc_id,))
        conn.commit()
        await event.answer("Channel Removed!", alert=True)
        txt, btns = get_force_sub_admin_menu()
        return await edit_menu(chat_id, msg_id, txt, btns)

    elif data == "adm_clear_fs_all":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        cursor.execute("DELETE FROM force_channels")
        set_setting("force_sub_channel", "")
        set_setting("force_sub_link", "")
        conn.commit()
        await event.answer("All Force Channels Cleared!", alert=True)
        txt, btns = get_force_sub_admin_menu()
        return await edit_menu(chat_id, msg_id, txt, btns)

    elif data == "fwd_photos_done":
        st = user_states.get(user_id) or {}
        photos = st.get("photos", [])
        caption_text = st.get("caption", "")
        ent_json = st.get("entities", "[]")
        if not photos:
            return await event.answer("Pehle kam se kam 1 photo bhejein!", alert=True)
        cursor.execute(
            "UPDATE users SET fwd_msg_mode = 'photo', fwd_msg_text = ?, fwd_msg_entities = ?, fwd_msg_photo = ? WHERE user_id = ?",
            (caption_text, ent_json, json.dumps(photos), user_id),
        )
        conn.commit()
        user_states[user_id] = {"step": "wait_fwd_count"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text(f'{len(photos)} Photos + Text Saved!')}</b>\n\n"
            f"<blockquote><b>{b_text('Step 2: Kitne DMs ko bhejna hai select karein ya Custom number bhejein:')}</b></blockquote>",
            get_fwd_count_buttons(),
        )
        return await event.answer("Saved!")

    elif data == "ad_photos_done":
        st = user_states.get(user_id) or {}
        photos = st.get("photos", [])
        caption_text = st.get("caption", DEFAULT_AD)
        ent_json = st.get("entities", "[]")
        if not photos:
            return await event.answer("Pehle kam se kam 1 photo bhejein!", alert=True)
        cursor.execute(
            "UPDATE users SET ad_mode = 'photo', ad_content = ?, ad_entities = ?, ad_photo = ? WHERE user_id = ?",
            (caption_text, ent_json, json.dumps(photos), user_id),
        )
        conn.commit()
        user_states.pop(user_id, None)
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text(f'GC Message Saved ({len(photos)} Photos + Text)!')}</b>\n\n"
            f"<blockquote><b>{b_text('Ab niche se Group Ads Start karein ya Timing set karein:')}</b></blockquote>",
            [
                [
                    c_btn(b_text("Start Group Ads Now"), callback_data="start_ads", style="green", icon_emoji_id="5445284980978621387"),
                    c_btn(b_text("Set Ads Timing"), callback_data="set_interval", style="blue", icon_emoji_id="5454182070156794055"),
                ],
                [c_btn(b_text("Back To Dashboard"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
            ],
        )
        return await event.answer("Ad Saved!")

    elif data == "jr_photos_done":
        st = user_states.get(user_id) or {}
        photos = st.get("photos", [])
        caption_text = st.get("caption", "")
        ent_json = st.get("entities", "[]")
        if not photos:
            return await event.answer("Pehle kam se kam 1 photo bhejein!", alert=True)
        cursor.execute(
            "UPDATE users SET jr_msg_mode = 'photo', jr_reply_text = ?, jr_entities = ?, jr_msg_photo = ? WHERE user_id = ?",
            (caption_text, ent_json, json.dumps(photos), user_id),
        )
        conn.commit()
        user_states[user_id] = {"step": "wait_jr_limit"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text(f'Join Request Saved ({len(photos)} Photos + Text)!')}</b>\n\n"
            f"<blockquote><b>{b_text('Step 3: Kitne members ko bhejna hai select karein ya Custom button dabayein:')}</b></blockquote>",
            get_jr_limit_buttons(),
        )
        return await event.answer("Saved!")

    elif data == "admin_deposit_requests":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        cursor.execute("SELECT id, user_id, plan_key, amount, utr FROM deposits WHERE status = 'pending' ORDER BY id DESC LIMIT 5")
        rows = cursor.fetchall()
        if not rows:
            return await edit_menu(chat_id, msg_id, f"<b>{b_text('No Pending Deposits')}</b>", [[c_btn(b_text("Back To Admin", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        dep_id, u_id, p_key, amt, utr = rows[0]
        req_txt = (
            f"📥 <b>{b_text('PENDING DEPOSIT REQUEST')}</b>\n\n"
            f"<blockquote>🆔 <b>ID:</b> <code>#{dep_id}</code>\n👤 <b>User:</b> <code>{u_id}</code>\n"
            f"👑 <b>Plan:</b> <code>{p_key}</code>\n💰 <b>Amount:</b> <code>₹{amt:.2f}</code>\n🧾 <b>UTR:</b> <code>{utr}</code></blockquote>"
        )
        btns = [
            [c_btn(b_text("Approve", icon_emoji_id="5206607081334906820"), callback_data=f"adm_appr_dep_{dep_id}", style="green"), c_btn(b_text("Reject", icon_emoji_id="5210952531676504517"), callback_data=f"adm_rej_dep_{dep_id}", style="red")],
            [c_btn(b_text("Back To Admin", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="blue")],
        ]
        return await edit_menu(chat_id, msg_id, req_txt, btns)

    elif data.startswith("adm_appr_dep_"):
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        dep_id = int(data.split("_")[3])
        cursor.execute("SELECT user_id, plan_key, amount, status FROM deposits WHERE id = ?", (dep_id,))
        row = cursor.fetchone()
        if not row or row[3] != "pending":
            return await event.answer("Already processed!", alert=True)
        t_user_id, p_key, _, _ = row
        cursor.execute("UPDATE deposits SET status = 'approved' WHERE id = ?", (dep_id,))
        conn.commit()
        days_to_give = PREMIUM_PLANS.get(p_key, {}).get("days", 3)
        add_premium_days(t_user_id, days_to_give)
        await sync_autoreply_clients(t_user_id)
        try:
            await send_panel(t_user_id, f"{E_CHECK} <b>{b_text(f'{days_to_give} Days Premium Activated!')}</b>")
        except Exception:
            pass
        await event.answer(f"Request #{dep_id} Approved!", alert=True)
        txt, btns = get_admin_panel_data()
        return await edit_menu(chat_id, msg_id, txt, btns)

    elif data.startswith("adm_rej_dep_"):
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        dep_id = int(data.split("_")[3])
        cursor.execute("SELECT user_id, status FROM deposits WHERE id = ?", (dep_id,))
        row = cursor.fetchone()
        if not row or row[1] != "pending":
            return await event.answer("Already processed!", alert=True)
        t_user_id = row[0]
        cursor.execute("UPDATE deposits SET status = 'rejected' WHERE id = ?", (dep_id,))
        conn.commit()
        try:
            await send_panel(t_user_id, f"{E_CROSS} <b>{b_text('Deposit Rejected.')}</b>")
        except Exception:
            pass
        await event.answer(f"Request #{dep_id} Rejected!", alert=True)
        txt, btns = get_admin_panel_data()
        return await edit_menu(chat_id, msg_id, txt, btns)

    elif data == "adm_stop_promo":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        admin_promo_stop_flags[user_id] = True
        return await event.answer("Stopping Promo Requests...", alert=True)

    elif data == "adm_promo_menu":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        cursor.execute("SELECT COUNT(*) FROM accounts")
        total_hosted = cursor.fetchone()[0]
        if total_hosted == 0:
            await edit_menu(
                chat_id,
                msg_id,
                f"{E_CROSS} <b>{b_text('NO HOSTED ACCOUNTS FOUND')}</b>\n\n"
                f"<blockquote><b>{b_text('Pehle kam se kam 1 Hosted Account add karein, phir Promo se requests bhej sakte hain.')}</b></blockquote>",
                [[c_btn(b_text("Back To Admin Panel"), callback_data="admin_panel", style="red", icon_emoji_id="5210952531676504517")]],
            )
            return await event.answer("No hosted accounts!", alert=True)
        user_states[user_id] = {"step": "adm_wait_promo_link"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_ROCKET} <b>{b_text('ADMIN PROMO REQUEST SENDER')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"• <b>{b_text('Available Hosted Accounts')}:</b> <code>{total_hosted}</code>\n"
            f"• <b>{b_text('Step 1')}:</b> {b_text('Channel / Group Link ya @Username bhejein:')}"
            f"</blockquote>",
            [[c_btn(b_text("Cancel"), callback_data="admin_panel", style="red", icon_emoji_id="5210952531676504517")]],
        )
        return await event.answer()

    elif data == "admin_panel":
        if not is_admin(user_id):
            return await event.answer("Admin Only!", alert=True)
        user_states.pop(user_id, None)
        txt, btns = get_admin_panel_data()
        await edit_menu(chat_id, msg_id, txt, btns)
        return await event.answer()

    elif data == "redeem_promo":
        user_states[user_id] = {"step": "wait_promo_code"}
        await edit_menu(chat_id, msg_id, f"{E_GIFT} <b>{b_text('Send Promo Code:')}</b>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]])
        return await event.answer()

    elif data == "refer_menu":
        if not BOT_USERNAME:
            me = await bot.get_me()
            BOT_USERNAME = me.username or "Bot"
        u = get_user(user_id)
        bonus = get_referral_bonus()
        ref_link = f"https://t.me/{BOT_USERNAME}?start=ref_{user_id}"
        txt = (
            f"{E_GIFT} <b>{b_text('REFER & EARN')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"• <b>{b_text('VIP Bonus')}:</b> +{REFERRAL_VIP_DAYS:g} {b_text('Din (24 Hours)')}\n"
            f"• <b>{b_text('Wallet Bonus')}:</b> <code>₹{bonus:.0f}</code>\n"
            f"• <b>{b_text('Referrals')}:</b> <code>{u['referrals_count']}</code>\n"
            f"• <b>{b_text('Link')}:</b> <code>{ref_link}</code>"
            f"</blockquote>"
        )
        await edit_menu(chat_id, msg_id, txt, [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]])
        return await event.answer()

    elif data == "adm_add_bal" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_add_bal"}
        await edit_menu(chat_id, msg_id, "Send <code>USER_ID AMOUNT</code>:", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_rem_bal" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_rem_bal"}
        await edit_menu(chat_id, msg_id, "Send <code>USER_ID AMOUNT</code>:", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_give_prem" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_give_prem"}
        await edit_menu(chat_id, msg_id, "Send <code>USER_ID DAYS</code>:", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_rem_prem" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_rem_prem"}
        await edit_menu(chat_id, msg_id, "Send <code>USER_ID</code>:", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_create_promo" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_create_promo"}
        await edit_menu(chat_id, msg_id, "Format: <code>CODE DAYS CASH MAX_USES</code>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_list_promos" and is_admin(user_id):
        cursor.execute("SELECT code, days, cash, used_count, max_uses FROM promocodes")
        rows = cursor.fetchall()
        p_list = "\n".join([f"• <code>{c}</code> -> {d}d + ₹{cash:.0f} ({u}/{m})" for c, d, cash, u, m in rows]) or "No promos."
        await edit_menu(chat_id, msg_id, f"<b>{b_text('PROMOS')}:</b>\n\n{p_list}", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_check_user" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_check_user"}
        await edit_menu(chat_id, msg_id, "Send <code>USER_ID</code>:", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_broadcast" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_broadcast"}
        await edit_menu(chat_id, msg_id, "Send broadcast message:", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "admin_stop_all" and is_admin(user_id):
        for uid, task in list(running_ads_tasks.items()):
            try:
                task.cancel()
            except Exception:
                pass
            cursor.execute("UPDATE users SET status = 0 WHERE user_id = ?", (uid,))
        conn.commit()
        running_ads_tasks.clear()
        await event.answer("All ads stopped!", alert=True)
        txt, btns = get_admin_panel_data()
        return await edit_menu(chat_id, msg_id, txt, btns)

    elif data == "admin_backup_db" and is_admin(user_id):
        try:
            conn.commit()
            try:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            except Exception:
                pass
            if not os.path.exists(DB_FILE):
                return await event.answer("Database file not found!", alert=True)
            with open(DB_FILE, "rb") as f_db:
                db_bytes = f_db.read()
            url_doc = f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument"
            await asyncio.to_thread(
                _http_post_multipart_sync,
                url_doc,
                {
                    "chat_id": str(chat_id),
                    "caption": f"{E_SHIELD} <b>{b_text('Safe Database Backup')}:</b> <code>{DB_FILE}</code>",
                    "parse_mode": "HTML",
                },
                "document",
                DB_FILE,
                "application/octet-stream",
                db_bytes,
            )
            return await event.answer("Database Backup Sent!", alert=True)
        except Exception as e:
            return await event.answer(f"Backup error: {str(e)[:40]}", alert=True)

    elif data == "admin_resync" and is_admin(user_id):
        cursor.execute("SELECT DISTINCT user_id FROM accounts")
        for (uid,) in cursor.fetchall():
            await sync_autoreply_clients(uid)
        await event.answer("Listeners resynced!", alert=True)
        txt, btns = get_admin_panel_data()
        return await edit_menu(chat_id, msg_id, txt, btns)

    if data in ["add_acc", "set_ad", "set_interval", "start_ads", "dm_toggle", "gc_toggle", "dm_set_text", "gc_set_text"]:
        if not has_premium(user_id):
            await event.answer("Premium Plan Required!", alert=True)
            txt, btns = get_premium_menu_data(user_id)
            return await edit_menu(chat_id, msg_id, txt, btns)

    if data == "set_interval":
        u_cur = get_user(user_id)
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_BELL} <b>{b_text('SET GROUP ADS TIMING / INTERVAL')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"{E_STAR} <b>{b_text('Current Interval')}:</b> <code>{u_cur['interval']}s</code>\n"
            f"{b_text('Niche preset select karein ya Custom Timing button dabayein:')}</blockquote>",
            [
                [c_btn(b_text("5 Min (300s)", icon_emoji_id="5447410659077661506"), callback_data="int_300", style="blue"), c_btn(b_text("10 Min (600s)", icon_emoji_id="5447410659077661506"), callback_data="int_600", style="blue")],
                [c_btn(b_text("15 Min (900s)", icon_emoji_id="5447410659077661506"), callback_data="int_900", style="blue"), c_btn(b_text("30 Min (1800s)", icon_emoji_id="5447410659077661506"), callback_data="int_1800", style="blue")],
                [c_btn(b_text("Custom Timing (Sec / Min)", icon_emoji_id="5427009714745517609"), callback_data="int_custom", style="green", icon_emoji_id="5427009714745517609")],
                [c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")],
            ],
        )
        await event.answer()

    elif data == "int_custom":
        user_states[user_id] = {"step": "wait_custom_interval"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_DIAM} <b>{b_text('CUSTOM GROUP ADS TIMING')}</b> {E_SPARK}\n\n"
            f"<blockquote>"
            f"<b>{b_text('Apna custom interval time bhejein:')}</b>\n"
            f"• Seconds ke liye number bhejein (e.g. <code>60</code>, <code>120</code>, <code>450</code>)\n"
            f"• Minutes ke liye <code>m</code> lagayein (e.g. <code>2m</code>, <code>7m</code>, <code>45m</code>)\n"
            f"• Hours ke liye <code>h</code> lagayein (e.g. <code>1h</code>)"
            f"</blockquote>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        return await event.answer()

    elif data.startswith("int_"):
        try:
            sec = int(data.split("_")[1])
            if sec < 10:
                raise ValueError()
        except (IndexError, ValueError):
            return await event.answer("Invalid interval!", alert=True)
        cursor.execute("UPDATE users SET interval = ? WHERE user_id = ?", (sec, user_id))
        conn.commit()
        await event.answer(f"Interval set to {sec}s!", alert=True)
        await send_dashboard_view(chat_id, user_id, msg_id)

    elif data == "set_ad":
        user_states[user_id] = {"step": "wait_ad"}
        await edit_menu(
            chat_id,
            msg_id,
            f"<b>{b_text('Send Photo+Caption, Text, or Post Link')}</b>",
            [[c_btn(b_text("Use Saved Messages", icon_emoji_id="5206607081334906820"), callback_data="ad_saved_mode", style="green")], [c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        await event.answer()

    elif data == "ad_saved_mode":
        cursor.execute("UPDATE users SET ad_mode = 'saved', ad_content = 'SAVED' WHERE user_id = ?", (user_id,))
        conn.commit()
        user_states.pop(user_id, None)
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text('GC Message Set (Saved Messages)!')}</b>\n\n"
            f"<blockquote><b>{b_text('Step 2: Ab Group Ads Start karein ya Timing set karein:')}</b></blockquote>",
            [
                [
                    c_btn(b_text("Start Group Ads Now"), callback_data="start_ads", style="green", icon_emoji_id="5445284980978621387"),
                    c_btn(b_text("Set Ads Timing"), callback_data="set_interval", style="blue", icon_emoji_id="5454182070156794055"),
                ],
                [c_btn(b_text("Back To Dashboard"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
            ],
        )
        return await event.answer("Saved Messages mode active!")

    elif data == "dm_toggle":
        u = get_user(user_id)
        new_st = 0 if u["dm_reply"] == 1 else 1
        cursor.execute("UPDATE users SET dm_reply = ? WHERE user_id = ?", (new_st, user_id))
        conn.commit()
        await sync_autoreply_clients(user_id)
        await event.answer(f"DM Auto-Reply {'ON' if new_st else 'OFF'}")
        await send_dashboard_view(chat_id, user_id, msg_id)

    elif data == "gc_toggle":
        u = get_user(user_id)
        new_st = 0 if u["gc_reply"] == 1 else 1
        cursor.execute("UPDATE users SET gc_reply = ? WHERE user_id = ?", (new_st, user_id))
        conn.commit()
        await sync_autoreply_clients(user_id)
        await event.answer(f"GC Auto-Reply {'ON' if new_st else 'OFF'}")
        await send_dashboard_view(chat_id, user_id, msg_id)

    elif data == "dm_set_text":
        user_states[user_id] = {"step": "wait_dm_text"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Send New DM Reply Message')}</b>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]])
        await event.answer()

    elif data == "gc_set_text":
        user_states[user_id] = {"step": "wait_gc_text"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Send New GC Reply Message')}</b>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]])
        await event.answer()

    elif data == "add_acc":
        accs = get_accounts(user_id)
        if not is_admin(user_id) and len(accs) >= MAX_ACCOUNTS:
            return await event.answer(f"Max {MAX_ACCOUNTS} accounts allowed!", alert=True)
        user_states[user_id] = {"step": "wait_phone", "menu_msg_id": msg_id}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Send Phone Number (+91...) or Session String')}</b>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]])
        await event.answer()

    elif data == "my_acc":
        accs = get_accounts(user_id)
        rows = "\n".join([f"• <code>{p}</code> — <b>{b_text('Active')}</b>" for _, p, _ in accs]) or b_text("No Accounts Added.")
        await edit_menu(chat_id, msg_id, f"{E_ROBOT} <b>{b_text('HOSTED ACCOUNTS')}</b>\n\n{rows}", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]])
        await event.answer()

    elif data == "del_acc":
        accs = get_accounts(user_id)
        if not accs:
            return await event.answer("No accounts!", alert=True)
        btns = [[c_btn(b_text(f"Delete {p}", icon_emoji_id="5210952531676504517"), callback_data=f"rm_{aid}", style="red")] for aid, p, _ in accs]
        btns.append([c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="blue")])
        await edit_menu(chat_id, msg_id, f"<b>{b_text('Select account to delete')}</b>", btns)
        await event.answer()

    elif data.startswith("rm_"):
        try:
            aid = int(data.split("_")[1])
        except (IndexError, ValueError):
            return await event.answer("Invalid account!", alert=True)
        t = userbot_tasks.pop(aid, None)
        if t and not t.done():
            t.cancel()
        for cl_key in (aid, f"{user_id}:{aid}"):
            cl = active_userbot_clients.pop(cl_key, None)
            if cl:
                try:
                    await cl.disconnect()
                except Exception:
                    pass
        cursor.execute("DELETE FROM accounts WHERE id = ? AND user_id = ?", (aid, user_id))
        conn.commit()
        await event.answer("Account removed!", alert=True)
        await send_dashboard_view(chat_id, user_id, msg_id)

    elif data == "start_ads":
        u = get_user(user_id)
        if not get_accounts(user_id):
            return await event.answer("Pehle Add Hosted Account karein!", alert=True)
        if u["status"] == 1:
            return await event.answer("Group Ads already running!", alert=True)
        if u["ad_mode"] == "text" and (u["ad_content"] or "").strip() == DEFAULT_AD:
            user_states[user_id] = {"step": "wait_ad"}
            await edit_menu(
                chat_id,
                msg_id,
                f"{E_CART} <b>{b_text('STEP 1: SET GC MESSAGE FIRST')}</b> {E_SPARK}\n\n"
                f"<blockquote><b>{b_text('Abhi koi GC Message set nahi hai. Pehle apna Photo + Text, Text, ya Post Link bhejein (ya Saved Messages choose karein):')}</b></blockquote>",
                [
                    [c_btn(b_text("Use Saved Messages"), callback_data="ad_saved_mode", style="green", icon_emoji_id="5206607081334906820")],
                    [c_btn(b_text("Back To Dashboard"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
                ],
            )
            return await event.answer("Pehle GC Message set karein!")
        cursor.execute("UPDATE users SET status = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        running_ads_tasks[user_id] = asyncio.create_task(ads_worker(user_id))
        await event.answer("Group Ads started!", alert=True)
        await send_dashboard_view(chat_id, user_id, msg_id)

    elif data == "stop_ads":
        cursor.execute("UPDATE users SET status = 0 WHERE user_id = ?", (user_id,))
        conn.commit()
        if user_id in running_ads_tasks:
            running_ads_tasks[user_id].cancel()
            running_ads_tasks.pop(user_id, None)
        await event.answer("Ads stopped!", alert=True)
        await send_dashboard_view(chat_id, user_id, msg_id)

    elif data == "jr_panel":
        if not has_premium(user_id):
            user_states.pop(user_id, None)
            await edit_menu(
                chat_id, msg_id,
                f"{E_LOCK} <b>{b_text('VIP ONLY FEATURE')}</b> {E_CROWN}\n\n"
                f"<blockquote>{E_CROSS} Join Request sirf <b>Premium</b> users ke liye hai.\n\n"
                f"{E_DIAM} VIP lo phir unlimited Join Request DMs use kar sakte ho.</blockquote>",
                [
                    [c_btn(b_text("Buy Premium", icon_emoji_id="5427009714745517609"), callback_data="premium_menu", style="green", icon_emoji_id="5427009714745517609")],
                    [c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")],
                ],
            )
            return await event.answer("VIP required!", alert=True)
        if not get_accounts(user_id):
            user_states.pop(user_id, None)
            return await event.answer("Pehle Account / Session add karein!", alert=True)

        camp = jr_campaigns.get(user_id) or {}
        if camp.get("status") == "running":
            camp["live_msg_id"] = msg_id
            await edit_menu(
                chat_id,
                msg_id,
                f"{E_ROCKET} <b>{b_text('JOIN REQUEST LIVE DMS TRACKER')}</b> {E_FIRE}\n\n"
                f"<blockquote>"
                f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{camp.get('title', 'Target')}</code>\n"
                f"{E_GEAR} <b>{b_text('Filter')}:</b> <code>{str(camp.get('filter', 'all')).upper()}</code>\n"
                f"{E_CHECK} <b>{b_text('DMs Sent')}:</b> <code>{camp.get('sent', 0)} / {camp.get('limit', 0)}</code>\n"
                f"{E_USER} <b>{b_text('Pending')}:</b> <code>{camp.get('pending', '—')}</code>\n"
                f"{E_STAR} <b>{b_text('Auto-Accept')}:</b> <code>{'ON' if camp.get('auto_accept') else 'OFF'}</code>"
                f"</blockquote>",
                get_jr_live_buttons(bool(camp.get("auto_accept"))),
            )
            return await event.answer()

        # Directly start Step 1 (just like Forward Message): ask for Channel Link / @Username
        user_states[user_id] = {"step": "wait_jr_link"}
        extra_rows = []
        if camp.get("chat_id") and camp.get("title"):
            extra_rows.append([
                c_btn(b_text(f"Use Saved: {str(camp.get('title'))[:20]}", icon_emoji_id="5206607081334906820"), callback_data="jr_use_saved_target", style="green", icon_emoji_id="5206607081334906820")
            ])
        extra_rows.append([
            c_btn(b_text("Select Hosted Account"), callback_data="jr_pick_acc", style="blue", icon_emoji_id="5373012449597335010"),
            c_btn(b_text("Check Live Status"), callback_data="jr_check", style="blue", icon_emoji_id="5328150786046175119"),
        ])
        extra_rows.append([
            c_btn(b_text("Back To Dashboard"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517"),
        ])
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_ROCKET} <b>{b_text('JOIN REQUEST PANEL')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"<b>{b_text('Step 1:')}</b> {b_text('Target Channel ka @username ya Invite Link (https://t.me/+...) bhejein.')}\n"
            f"<b>{b_text('Step 2:')}</b> {b_text('Message set karein (supports {first_name}, {username}, {user_id}).')}\n"
            f"<b>{b_text('Step 3:')}</b> {b_text('Kitne members ko bhejna hai select karein.')}\n"
            f"<b>{b_text('Step 4:')}</b> {b_text('All / Premium / Recently / Online filter choose karke Start karein.')}"
            f"</blockquote>",
            extra_rows,
        )
        return await event.answer()

    elif data == "jr_saved_mode":
        cursor.execute("UPDATE users SET jr_msg_mode = 'saved', jr_reply_text = 'SAVED', jr_entities = '[]', jr_msg_photo = NULL WHERE user_id = ?", (user_id,))
        conn.commit()
        user_states[user_id] = {"step": "wait_jr_limit"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text('Saved Message Forward Mode Set!')}</b>\n\n"
            f"<blockquote><b>{b_text('Step 3: Kitne members ko forward bhejna hai wo select karein ya Custom button dabayein:')}</b></blockquote>",
            get_jr_limit_buttons(),
        )
        return await event.answer("Saved Messages mode set!")

    elif data == "jr_use_saved_target":
        camp = jr_campaigns.get(user_id)
        if not camp or not camp.get("chat_id"):
            return await event.answer("Koi saved channel nahi hai!", alert=True)
        u = get_user(user_id)
        old_msg = bool((u.get("jr_reply_text") or "").strip() or (u.get("jr_msg_photo") or "").strip())
        user_states[user_id] = {"step": "wait_jr_text"}
        btns = [
            [c_btn(b_text("Use Saved Messages", icon_emoji_id="5206607081334906820"), callback_data="jr_saved_mode", style="green", icon_emoji_id="5206607081334906820")],
        ]
        if old_msg:
            btns.append([c_btn(b_text("Use Previous Message", icon_emoji_id="5206607081334906820"), callback_data="jr_use_prev_msg", style="blue", icon_emoji_id="5206607081334906820")])
        btns.append([c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")])
        safe_title = html.escape(str(camp.get("title") or "Target"))
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text('Target Selected')}:</b> <code>{safe_title}</code> (<code>{camp.get('pending', 0)}</code> Pending)\n\n"
            f"<blockquote><b>{b_text('Step 2: Apna Message (Text, Photo+Caption, ya Post Link) bhejein, ya Saved Messages select karein:')}</b>\n"
            f"<i>{b_text('Jo message bhejoge wahi exact forward/send hoga!')}</i></blockquote>",
            btns,
        )
        return await event.answer()

    elif data == "jr_use_prev_msg":
        u = get_user(user_id)
        if not (u.get("jr_reply_text") or "").strip() and not (u.get("jr_msg_photo") or "").strip():
            return await event.answer("Koi previous message saved nahi hai!", alert=True)
        user_states[user_id] = {"step": "wait_jr_limit"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text('Previous Message Selected!')}</b>\n\n"
            f"<blockquote><b>{b_text('Step 3: Kitne members ko DM bhejna hai wo select karein ya custom number type karein:')}</b></blockquote>",
            get_jr_limit_buttons(),
        )
        return await event.answer()

    elif data == "jr_pick_acc":
        accs = get_accounts(user_id)
        if not accs:
            return await event.answer("No hosted accounts!", alert=True)
        acc_btns = [
            [c_btn(b_text(f"Use Account: {p}"), callback_data=f"jr_use_acc_{aid}", style="green", icon_emoji_id="5373012449597335010")]
            for aid, p, _ in accs
        ]
        acc_btns.append([c_btn(b_text("Back To Join Request"), callback_data="jr_panel", style="red", icon_emoji_id="5210952531676504517")])
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_ROBOT} <b>{b_text('SELECT HOSTED ACCOUNT FOR JOIN REQUEST')}</b>\n\n"
            f"<blockquote><b>{b_text('Choose which hosted account will scan & send Join Request DMs:')}</b></blockquote>",
            acc_btns,
        )
        return await event.answer()

    elif data.startswith("jr_use_acc_"):
        try:
            aid = int(data.split("_")[3])
        except (IndexError, ValueError):
            return await event.answer("Invalid account!", alert=True)
        camp = jr_campaigns.setdefault(user_id, {})
        camp["preferred_acc_id"] = aid
        camp["acc_id"] = aid
        user_states[user_id] = {"step": "wait_jr_link"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHECK} <b>{b_text('Hosted Account Selected!')}</b>\n\n"
            f"<blockquote><b>{b_text('Step 1: Ab Target Channel ka @username ya Invite Link bhejein:')}</b></blockquote>",
            [[c_btn(b_text("Cancel"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")]],
        )
        return await event.answer("Account Selected!")

    elif data == "jr_target":
        if not has_premium(user_id):
            return await event.answer("VIP required!", alert=True)
        user_states[user_id] = {"step": "wait_jr_link"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_STAR} <b>{b_text('STEP 1: ENTER TARGET CHANNEL / INVITE LINK')}</b>\n\n"
            f"<blockquote><b>{b_text('Channel @username ya invite link bhejein:')}</b></blockquote>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        return await event.answer()

    elif data == "jr_set_text":
        user_states[user_id] = {"step": "wait_jr_text"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_CHAT} <b>{b_text('STEP 2: SEND JOIN REQUEST MESSAGE')}</b>\n\n"
            f"<blockquote><b>{b_text('Join request users ko bhejne wala message bhejein:')}</b>\n"
            f"<i>{b_text('Variables: {first_name}, {username}, {user_id}')}</i></blockquote>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        return await event.answer()

    elif data == "jr_start_ask":
        if not has_premium(user_id):
            return await event.answer("VIP required!", alert=True)
        camp = jr_campaigns.get(user_id)
        if not camp or not camp.get("chat_id"):
            return await event.answer("Pehle target channel link bhejein!", alert=True)
        u = get_user(user_id)
        if not (u.get("jr_reply_text") or "").strip() and not (u.get("jr_msg_photo") or "").strip():
            return await event.answer("Pehle message set karein!", alert=True)
        user_states[user_id] = {"step": "wait_jr_limit"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_ROCKET} <b>{b_text('STEP 3: SELECT MEMBERS COUNT')}</b> {E_CROWN}\n\n"
            f"<blockquote><b>{b_text('Kitne join request members ko DM bhejna hai select karein ya Custom button dabayein:')}</b></blockquote>",
            get_jr_limit_buttons(),
        )
        return await event.answer()

    elif data == "jr_set_lim_custom":
        if not has_premium(user_id):
            return await event.answer("VIP required!", alert=True)
        user_states[user_id] = {"step": "wait_jr_limit"}
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_DIAM} <b>{b_text('ENTER CUSTOM MEMBERS COUNT')}</b> {E_SPARK}\n\n"
            f"<blockquote><b>{b_text('Kitne members ko DM bhejna hai wo number type karke bhejein')}</b> (e.g. <code>75</code>, <code>250</code>, <code>1500</code>, <code>5000</code>):</blockquote>",
            [[c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        return await event.answer()

    elif data.startswith("jr_set_lim_"):
        if not has_premium(user_id):
            return await event.answer("VIP required!", alert=True)
        parts = data.split("_")
        raw_part = parts[3] if len(parts) > 3 else ""
        camp = jr_campaigns.setdefault(user_id, {})
        if raw_part == "all":
            lim_val = max(int(camp.get("pending") or 5000), 5000)
        else:
            try:
                lim_val = int(raw_part)
                if lim_val <= 0:
                    raise ValueError()
            except ValueError:
                return await event.answer("Invalid members limit!", alert=True)
        camp["limit"] = lim_val
        user_states.pop(user_id, None)
        safe_title = html.escape(str(camp.get("title") or "Target"))
        txt = (
            f"{E_GEAR} <b>{b_text('STEP 4: SELECT AUDIENCE FILTER')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{safe_title}</code>\n"
            f"{E_STAR} <b>{b_text('Members Limit')}:</b> <code>{lim_val}</code>\n\n"
            f"{b_text('Kis type ke users ko bhejna hai choose karein:')}</blockquote>"
        )
        await edit_menu(chat_id, msg_id, txt, get_jr_filter_buttons())
        return await event.answer(f"Members set: {lim_val}")

    elif data.startswith("jr_pick_filter_"):
        if not has_premium(user_id):
            return await event.answer("VIP required!", alert=True)
        mode = data.replace("jr_pick_filter_", "")
        camp = jr_campaigns.setdefault(user_id, {})
        camp["filter"] = mode
        u = get_user(user_id)
        preview_msg = html.escape((u.get("jr_reply_text") or ("Media" if u.get("jr_msg_photo") else ""))[:90])
        aa_on = bool(camp.get("auto_accept"))
        lim_disp = camp.get("limit") or 500
        safe_title = html.escape(str(camp.get("title") or "Target"))
        txt = (
            f"{E_CROWN} <b>{b_text('STEP 5: READY TO START JOIN REQUEST')}</b> {E_FIRE}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{safe_title}</code>\n"
            f"{E_USER} <b>{b_text('Pending')}:</b> <code>{camp.get('pending', '—')}</code>\n"
            f"{E_STAR} <b>{b_text('Target Members')}:</b> <code>{lim_disp}</code>\n"
            f"{E_GEAR} <b>{b_text('Audience Filter')}:</b> <code>{mode.upper()}</code>\n"
            f"{E_CHECK} <b>{b_text('Auto-Accept After DM')}:</b> <code>{'ON' if aa_on else 'OFF'}</code>\n"
            f"{E_CHAT} <b>{b_text('Message')}:</b> <code>{preview_msg}</code>"
            f"</blockquote>"
        )
        btns = [
            [c_btn(b_text("Start Join Request Now", icon_emoji_id="5445284980978621387"), callback_data="jr_launch_now", style="green", icon_emoji_id="5445284980978621387")],
            [
                c_btn(b_text(f"Auto-Accept: {'ON' if aa_on else 'OFF'}", icon_emoji_id="5206607081334906820"), callback_data="jr_pre_toggle_aa", style="green" if aa_on else "blue", icon_emoji_id="5206607081334906820"),
                c_btn(b_text("Change Filter", icon_emoji_id="5341715473882955310"), callback_data=f"jr_set_lim_{lim_disp}", style="blue", icon_emoji_id="5341715473882955310"),
            ],
            [c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")],
        ]
        await edit_menu(chat_id, msg_id, txt, btns)
        return await event.answer()

    elif data == "jr_pre_toggle_aa":
        camp = jr_campaigns.setdefault(user_id, {})
        camp["auto_accept"] = not bool(camp.get("auto_accept"))
        mode = camp.get("filter") or "all"
        u = get_user(user_id)
        preview_msg = html.escape((u.get("jr_reply_text") or ("Media" if u.get("jr_msg_photo") else ""))[:90])
        aa_on = bool(camp.get("auto_accept"))
        lim_disp = camp.get("limit") or 500
        safe_title = html.escape(str(camp.get("title") or "Target"))
        txt = (
            f"{E_CROWN} <b>{b_text('STEP 5: READY TO START JOIN REQUEST')}</b> {E_FIRE}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{safe_title}</code>\n"
            f"{E_USER} <b>{b_text('Pending')}:</b> <code>{camp.get('pending', '—')}</code>\n"
            f"{E_STAR} <b>{b_text('Target Members')}:</b> <code>{lim_disp}</code>\n"
            f"{E_GEAR} <b>{b_text('Audience Filter')}:</b> <code>{mode.upper()}</code>\n"
            f"{E_CHECK} <b>{b_text('Auto-Accept After DM')}:</b> <code>{'ON' if aa_on else 'OFF'}</code>\n"
            f"{E_CHAT} <b>{b_text('Message')}:</b> <code>{preview_msg}</code>"
            f"</blockquote>"
        )
        btns = [
            [c_btn(b_text("Start Join Request Now", icon_emoji_id="5445284980978621387"), callback_data="jr_launch_now", style="green", icon_emoji_id="5445284980978621387")],
            [
                c_btn(b_text(f"Auto-Accept: {'ON' if aa_on else 'OFF'}", icon_emoji_id="5206607081334906820"), callback_data="jr_pre_toggle_aa", style="green" if aa_on else "blue", icon_emoji_id="5206607081334906820"),
                c_btn(b_text("Change Filter", icon_emoji_id="5341715473882955310"), callback_data=f"jr_set_lim_{lim_disp}", style="blue", icon_emoji_id="5341715473882955310"),
            ],
            [c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")],
        ]
        await edit_menu(chat_id, msg_id, txt, btns)
        return await event.answer(f"Auto-Accept {'ON' if aa_on else 'OFF'}")

    elif data == "jr_toggle_autoaccept":
        camp = jr_campaigns.setdefault(user_id, {})
        camp["auto_accept"] = not bool(camp.get("auto_accept"))
        await event.answer(f"Auto-Accept {'ON' if camp['auto_accept'] else 'OFF'}")
        return await edit_menu(
            chat_id,
            msg_id,
            f"{E_ROCKET} <b>{b_text('JOIN REQUEST LIVE DMS TRACKER')}</b> {E_FIRE}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{camp.get('title', 'Target')}</code>\n"
            f"{E_GEAR} <b>{b_text('Filter')}:</b> <code>{str(camp.get('filter', 'all')).upper()}</code>\n"
            f"{E_CHECK} <b>{b_text('DMs Sent')}:</b> <code>{camp.get('sent', 0)} / {camp.get('limit', 0)}</code>\n"
            f"{E_USER} <b>{b_text('Pending')}:</b> <code>{camp.get('pending', '—')}</code>\n"
            f"{E_STAR} <b>{b_text('Auto-Accept')}:</b> <code>{'ON' if camp.get('auto_accept') else 'OFF'}</code>"
            f"</blockquote>",
            get_jr_live_buttons(bool(camp.get("auto_accept"))),
        )

    elif data == "jr_launch_now" or data.startswith("jr_filter_"):
        if data.startswith("jr_filter_"):
            mode = data.replace("jr_filter_", "")
        else:
            mode = (jr_campaigns.get(user_id) or {}).get("filter") or "all"
        camp = jr_campaigns.get(user_id)
        if not camp or not camp.get("chat_id"):
            return await event.answer("Pehle target channel link bhejein!", alert=True)
        if camp.get("status") == "running":
            return await event.answer("Already running!", alert=True)
        camp["filter"] = mode
        camp["live_msg_id"] = msg_id
        asyncio.create_task(jr_campaign_worker(user_id))
        await edit_menu(
            chat_id,
            msg_id,
            f"{E_ROCKET} <b>{b_text('JOIN REQUEST LIVE DMS TRACKER')}</b> {E_FIRE}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{camp.get('title', 'Target')}</code>\n"
            f"{E_GEAR} <b>{b_text('Filter')}:</b> <code>{mode.upper()}</code>\n"
            f"{E_CHECK} <b>{b_text('DMs Sent')}:</b> <code>0 / {camp.get('limit')}</code>\n"
            f"{E_USER} <b>{b_text('Pending')}:</b> <code>{camp.get('pending', '—')}</code>\n"
            f"{E_STAR} <b>{b_text('Auto-Accept')}:</b> <code>{'ON' if camp.get('auto_accept') else 'OFF'}</code>"
            f"</blockquote>",
            get_jr_live_buttons(bool(camp.get("auto_accept"))),
        )
        return await event.answer("Join Request Started!")

    elif data == "jr_check":
        camp = jr_campaigns.get(user_id) or {}
        camp["live_msg_id"] = msg_id
        status = camp.get("status", "idle")
        sent = camp.get("sent", 0)
        limit = camp.get("limit", 0)
        pending = camp.get("pending", "—")
        scanned = camp.get("scanned", 0)
        priv = camp.get("privacy", 0)
        failed = camp.get("failed", 0) + camp.get("spam", 0)
        acc_c = camp.get("accepted", 0)
        filt = str(camp.get("filter", "all")).upper()
        paused = camp.get("paused", False)
        st_text = "PAUSED" if paused else status.upper()
        txt = (
            f"{E_GEAR} <b>{b_text('JOIN REQUEST LIVE DMS STATUS')}</b> {E_SPARK}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{camp.get('title', 'Not Set')}</code>\n"
            f"{E_FIRE} <b>{b_text('Status')}:</b> <code>{st_text}</code> | <b>{b_text('Filter')}:</b> <code>{filt}</code>\n"
            f"{E_CHECK} <b>{b_text('DMs Sent')}:</b> <code>{sent} / {limit}</code>\n"
            f"{E_USER} <b>{b_text('Scanned')}:</b> <code>{scanned}</code> | <b>{b_text('Pending')}:</b> <code>{pending}</code>\n"
            f"{E_LOCK} <b>{b_text('Privacy Blocked')}:</b> <code>{priv}</code> | {E_CROSS} <b>{b_text('Failed')}:</b> <code>{failed}</code>\n"
            f"{E_CROWN} <b>{b_text('Auto-Accepted')}:</b> <code>{acc_c}</code>"
            f"</blockquote>"
        )
        await edit_menu(chat_id, msg_id, txt, get_jr_live_buttons(bool(camp.get("auto_accept"))))
        return await event.answer("Refreshed!")

    elif data == "jr_stop":
        camp = jr_campaigns.get(user_id)
        if not camp:
            return await event.answer("No campaign", alert=True)
        camp["stop"] = True
        camp["paused"] = False
        camp["status"] = "stopped"
        await edit_menu(
            chat_id, msg_id,
            f"{E_CROSS} <b>{b_text('JR Campaign Stopped')}</b>\n\n"
            f"<blockquote>{E_ROCKET} <b>Sent:</b> <code>{camp.get('sent', 0)}/{camp.get('limit', 0)}</code></blockquote>",
            [
                [c_btn(b_text("Restart Campaign", icon_emoji_id="5445284980978621387"), callback_data="jr_restart", style="green", icon_emoji_id="5445284980978621387")],
                [c_btn(b_text("JR Panel", icon_emoji_id="5445284980978621387"), callback_data="jr_panel", style="blue"), c_btn(b_text("Dashboard", icon_emoji_id="5206607081334906820"), callback_data="back_home", style="green")],
            ],
        )
        return await event.answer("Stopped!")

    elif data == "jr_pause":
        camp = jr_campaigns.get(user_id)
        if not camp or camp.get("status") != "running":
            return await event.answer("No running campaign", alert=True)
        camp["paused"] = True
        await event.answer("Paused!")
        return await edit_menu(
            chat_id, msg_id,
            f"{E_WARN} <b>{b_text('JR Campaign Paused')}</b>\n\n"
            f"<blockquote>{E_ROCKET} <b>Sent so far:</b> <code>{camp.get('sent', 0)}/{camp.get('limit', 0)}</code></blockquote>",
            [
                [c_btn(b_text("Resume Now", icon_emoji_id="5206607081334906820"), callback_data="jr_resume", style="green", icon_emoji_id="5206607081334906820")],
                [c_btn(b_text("Stop", icon_emoji_id="5210952531676504517"), callback_data="jr_stop", style="red"), c_btn(b_text("JR Panel", icon_emoji_id="5445284980978621387"), callback_data="jr_panel", style="blue")],
            ],
        )

    elif data == "jr_resume":
        camp = jr_campaigns.get(user_id)
        if not camp:
            return await event.answer("No campaign", alert=True)
        camp["paused"] = False
        if camp.get("status") != "running":
            camp["status"] = "running"
            camp["stop"] = False
            asyncio.create_task(jr_campaign_worker(user_id))
        await event.answer("Resumed!")
        return await edit_menu(
            chat_id, msg_id,
            f"{E_CHECK} <b>{b_text('JR Campaign Resumed')}</b> {E_ROCKET}\n\n"
            f"<blockquote>{E_STAR} <b>Sent:</b> <code>{camp.get('sent', 0)}/{camp.get('limit', 0)}</code></blockquote>",
            [
                [c_btn(b_text("Check Status", icon_emoji_id="5328150786046175119"), callback_data="jr_check", style="blue"), c_btn(b_text("Stop", icon_emoji_id="5210952531676504517"), callback_data="jr_stop", style="red")],
                [c_btn(b_text("JR Panel", icon_emoji_id="5445284980978621387"), callback_data="jr_panel", style="blue"), c_btn(b_text("Dashboard", icon_emoji_id="5206607081334906820"), callback_data="back_home", style="green")],
            ],
        )

    elif data == "jr_restart":
        camp = jr_campaigns.get(user_id)
        if not camp or not camp.get("chat_id"):
            return await event.answer("Pehle target set karo!", alert=True)
        camp["stop"] = True
        camp["paused"] = False
        await asyncio.sleep(0.3)
        camp["stop"] = False
        camp["sent"] = 0
        camp["status"] = "running"
        asyncio.create_task(jr_campaign_worker(user_id))
        await edit_menu(
            chat_id, msg_id,
            f"{E_ROCKET} <b>{b_text('JR Campaign Restarted')}</b> {E_FIRE}\n\n"
            f"<blockquote>{E_GEAR} <b>Filter:</b> <code>{camp.get('filter', 'all')}</code>\n"
            f"{E_STAR} <b>Limit:</b> <code>{camp.get('limit')}</code></blockquote>",
            [
                [c_btn(b_text("Check Status", icon_emoji_id="5328150786046175119"), callback_data="jr_check", style="blue"), c_btn(b_text("Stop", icon_emoji_id="5210952531676504517"), callback_data="jr_stop", style="red")],
                [c_btn(b_text("JR Panel", icon_emoji_id="5445284980978621387"), callback_data="jr_panel", style="blue"), c_btn(b_text("Dashboard", icon_emoji_id="5206607081334906820"), callback_data="back_home", style="green")],
            ],
        )
        return await event.answer("Restarted!")

    elif data == "adm_set_upi_id" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_upi_id"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('EDIT UPI ID')}</b>\n\nCurrent: <code>{get_upi_id()}</code>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_set_upi_name" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_upi_name"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('EDIT UPI NAME')}</b>\n\nCurrent: <code>{get_upi_name()}</code>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_set_support" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_support"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('EDIT SUPPORT USER')}</b>\n\nCurrent: <code>{get_support_user()}</code>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_set_ref_bonus" and is_admin(user_id):
        user_states[user_id] = {"step": "adm_wait_ref_bonus"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('EDIT REFERRAL BONUS')}</b>\n\nCurrent: <code>₹{get_referral_bonus()}</code>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_jr_free_limit":
        if not is_admin(user_id):
            return await event.answer("Admin only", alert=True)
        user_states[user_id] = {"step": "adm_wait_jr_free_limit"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('JR LIMIT')}</b>\n\nCurrent: <code>{get_jr_free_limit()}</code>", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_fwd_speed":
        if not is_admin(user_id):
            return await event.answer("Admin only", alert=True)
        user_states[user_id] = {"step": "adm_wait_fwd_speed"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('FORWARD SPEED (DELAY IN SECONDS)')}</b>\n\nCurrent: <code>{get_fwd_delay()}</code>s", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_gc_speed":
        if not is_admin(user_id):
            return await event.answer("Admin only", alert=True)
        user_states[user_id] = {"step": "adm_wait_gc_speed"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('GC MESSAGE SPEED (DELAY IN SECONDS)')}</b>\n\nCurrent: <code>{get_gc_delay()}</code>s", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "adm_jr_speed":
        if not is_admin(user_id):
            return await event.answer("Admin only", alert=True)
        user_states[user_id] = {"step": "adm_wait_jr_speed"}
        await edit_menu(chat_id, msg_id, f"<b>{b_text('JR SEND SPEED')}</b>\n\nCurrent: <code>{get_jr_delay()}</code>s", [[c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]])
        return await event.answer()

    elif data == "logs":
        logs = user_logs.get(user_id, [b_text("No logs yet.")])
        await edit_menu(
            chat_id,
            msg_id,
            f"<b>{b_text('LOGS')}</b>\n\n<code>" + "\n".join(logs) + "</code>",
            [[c_btn(b_text("Refresh", icon_emoji_id="5206607081334906820"), callback_data="logs", style="green"), c_btn(b_text("Back", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]],
        )
        await event.answer()


@bot.on(events.NewMessage)
async def input_handler(event):
    if not event.is_private:
        return
    if event.raw_text and event.raw_text.startswith("/"):
        return
    user_id = event.sender_id
    if not user_id or user_id not in user_states:
        return

    state = user_states[user_id]
    step = state.get("step")
    back_btn = [[c_btn(b_text("Back To Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]]
    adm_back_btn = [[c_btn(b_text("Back To Admin Panel", icon_emoji_id="5210952531676504517"), callback_data="admin_panel", style="red")]]
    fs_back_btn = [[c_btn(b_text("Back To Force Sub", icon_emoji_id="5210952531676504517"), callback_data="adm_force_sub_menu", style="red")]]

    if step == "wait_jr_accept_target":
        parts = (event.raw_text or "").strip().split()
        if not parts:
            return await send_panel(event.chat_id, f"<b>{b_text('Channel link/username bhejein!')}</b>", back_btn)
        target_ch = parts[0]
        lim = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else get_jr_free_limit()
        user_states.pop(user_id, None)
        await send_panel(event.chat_id, f"⏳ <b>{b_text('Accepting Join Requests')}</b> (<code>{lim}</code>)...")
        return await jr_accept_worker(user_id, target_ch, lim)

    if step == "adm_wait_promo_link" and is_admin(user_id):
        p_link = (event.raw_text or "").strip()
        if not p_link:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid link ya @username bhejein!')}</b>", adm_back_btn)
        user_states[user_id] = {"step": "adm_wait_promo_count", "promo_link": p_link}
        return await send_panel(
            event.chat_id,
            f"{E_CHECK} <b>{b_text('Link Saved')}:</b> <code>{p_link}</code>\n\n"
            f"<blockquote><b>{b_text('Step 2: Kitni requests bhejni hain wo number bhejein')}</b> (e.g. <code>25</code>):</blockquote>",
            adm_back_btn,
        )

    if step == "adm_wait_promo_count" and is_admin(user_id):
        raw_c = (event.raw_text or "").strip()
        if not raw_c.isdigit() or int(raw_c) < 1:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number enter karein (minimum 1)!')}</b>", adm_back_btn)
        cursor.execute("SELECT COUNT(*) FROM accounts")
        max_avail = cursor.fetchone()[0]
        req_cnt = min(int(raw_c), max_avail) if max_avail > 0 else int(raw_c)
        p_link = state.get("promo_link", "")
        user_states[user_id] = {"step": "adm_wait_promo_delay", "promo_link": p_link, "promo_count": req_cnt}
        return await send_panel(
            event.chat_id,
            f"{E_CHECK} <b>{b_text('Requests Count')}:</b> <code>{req_cnt}</code> (<code>{max_avail}</code> {b_text('Hosted')})\n\n"
            f"<blockquote><b>{b_text('Step 3: Har request ke beech kitne minute delay rakhna hai?')}</b>\n"
            f"<i>{b_text('Minutes mein number bhejein (e.g. 1, 2, 0.5 ya 0):')}</i></blockquote>",
            adm_back_btn,
        )

    if step == "adm_wait_promo_delay" and is_admin(user_id):
        try:
            d_min = float((event.raw_text or "").strip())
            if d_min < 0 or d_min > 1440:
                raise ValueError()
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid minute number bhejein (e.g. 1, 2, 0.5):')}</b>", adm_back_btn)
        p_link = state.get("promo_link", "")
        req_cnt = int(state.get("promo_count") or 1)
        user_states.pop(user_id, None)
        task = asyncio.create_task(admin_promo_request_worker(event.chat_id, user_id, p_link, req_cnt, d_min))
        admin_promo_tasks[user_id] = task
        return await send_panel(
            event.chat_id,
            f"{E_ROCKET} <b>{b_text('Promo Queue Scheduled!')}</b>\n\n"
            f"<blockquote>"
            f"• <b>{b_text('Target')}:</b> <code>{p_link}</code>\n"
            f"• <b>{b_text('Count')}:</b> <code>{req_cnt}</code>\n"
            f"• <b>{b_text('Delay')}:</b> <code>{d_min:g} {b_text('Min')}</code>"
            f"</blockquote>",
            adm_back_btn,
        )

    if step == "adm_wait_new_user_free" and is_admin(user_id):
        try:
            val = float((event.raw_text or "").strip())
            if val < 0:
                raise ValueError()
            set_setting("new_user_free_days", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('New Users Free Limit Set')}:</b> <code>{val:g} Days</code>", adm_back_btn)
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejein (e.g. 1)')}</b>")

    if step == "adm_wait_myst_title" and is_admin(user_id):
        val = (event.raw_text or "").strip()
        if val:
            set_setting("mystery_box_title", val)
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Mystery Title Set')}:</b> <b>{b_text(val)}</b>", adm_back_btn)
        return await send_panel(event.chat_id, f"<b>{b_text('Valid title bhejein')}</b>")

    if step == "adm_wait_myst_days" and is_admin(user_id):
        try:
            val = float((event.raw_text or "").strip())
            if val < 0:
                raise ValueError()
            set_setting("mystery_reward_days", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Mystery VIP Days Set')}:</b> <code>{val:g}d</code>", adm_back_btn)
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejein')}</b>")

    if step == "adm_wait_myst_cash" and is_admin(user_id):
        try:
            val = float((event.raw_text or "").strip())
            if val < 0:
                raise ValueError()
            set_setting("mystery_reward_cash", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Mystery Cash Set')}:</b> <code>₹{val:g}</code>", adm_back_btn)
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejein')}</b>")

    if step == "adm_wait_myst_lim" and is_admin(user_id):
        try:
            val = int((event.raw_text or "").strip())
            if val < 1:
                raise ValueError()
            set_setting("mystery_daily_limit", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Mystery Daily Limit Set')}:</b> <code>{val}/day</code>", adm_back_btn)
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejein')}</b>")

    if step == "adm_wait_dice_lim" and is_admin(user_id):
        try:
            val = int((event.raw_text or "").strip())
            if val < 1:
                raise ValueError()
            set_setting("dice_daily_limit", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Dice Daily Rolls Set')}:</b> <code>{val}/day</code>", adm_back_btn)
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejein')}</b>")

    if step == "adm_wait_bot_name" and is_admin(user_id):
        new_name = (event.raw_text or "").strip()
        if new_name:
            set_setting("bot_display_name", new_name)
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Bot Name Changed')}:</b> <b>{b_text(new_name)}</b>", adm_back_btn)

    elif step == "adm_wait_dash_photo" and is_admin(user_id):
        if event.photo:
            file_path = f"{MEDIA_DIR}/dashboard_banner.jpg"
            await event.download_media(file=file_path)
            set_setting("dashboard_photo", file_path)
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Dashboard Photo Updated')}</b>", adm_back_btn)
        return await send_panel(event.chat_id, f"<b>{b_text('Valid photo bhejein!')}</b>", adm_back_btn)

    elif step == "adm_wait_fwd_speed" and is_admin(user_id):
        try:
            val = float((event.raw_text or "").strip())
            if val < 0 or val > 60:
                raise ValueError()
            set_setting("fwd_send_delay", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Forward Speed Set')}:</b> <code>{val}s</code>", adm_back_btn)
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejo (0 se 60)')}</b>", adm_back_btn)

    elif step == "adm_wait_gc_speed" and is_admin(user_id):
        try:
            val = float((event.raw_text or "").strip())
            if val < 0 or val > 60:
                raise ValueError()
            set_setting("gc_send_delay", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('GC Message Speed Set')}:</b> <code>{val}s</code>", adm_back_btn)
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejo (0 se 60)')}</b>", adm_back_btn)

    elif step == "wait_custom_interval":
        raw_t = (event.raw_text or "").strip().lower()
        sec_val = None
        try:
            if raw_t.endswith("h") and raw_t[:-1].replace(".", "", 1).isdigit():
                sec_val = int(float(raw_t[:-1]) * 3600)
            elif raw_t.endswith("m") and raw_t[:-1].replace(".", "", 1).isdigit():
                sec_val = int(float(raw_t[:-1]) * 60)
            elif raw_t.endswith("s") and raw_t[:-1].isdigit():
                sec_val = int(raw_t[:-1])
            elif raw_t.isdigit():
                sec_val = int(raw_t)
        except Exception:
            sec_val = None

        if sec_val is None or sec_val < 10 or sec_val > 86400:
            return await send_panel(
                event.chat_id,
                f"{E_CROSS} <b>{b_text('Valid timing bhejein (minimum 10s, e.g. 60, 5m, 1h):')}</b>",
                back_btn,
            )
        cursor.execute("UPDATE users SET interval = ? WHERE user_id = ?", (sec_val, user_id))
        conn.commit()
        user_states.pop(user_id, None)
        return await send_panel(
            event.chat_id,
            f"{E_CHECK} <b>{b_text('Custom Group Ads Timing Set!')}</b>\n\n"
            f"<blockquote>{E_BELL} <b>{b_text('New Cycle Interval')}:</b> <code>{sec_val}s</code></blockquote>",
            back_btn,
        )

    elif step == "wait_fwd_count":
        txt = (event.raw_text or "").strip()
        if not txt.isdigit() or int(txt) <= 0:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number enter karein')}</b>:", back_btn)
        limit = int(txt)
        user_states.pop(user_id, None)
        asyncio.create_task(forward_all_dms_worker(user_id, limit))
        return await send_panel(event.chat_id, f"{E_ROCKET} <b>{b_text('DMs Forwarding Started')}</b> (<code>{limit}</code>)", back_btn)

    elif step == "wait_fwd_msg":
        has_real_media = bool(event.photo or event.video or event.document or event.gif or event.sticker)
        if has_real_media:
            idx_num = len(state.get("photos", [])) + 1
            dl_path = await event.download_media(file=f"{MEDIA_DIR}/fwd_{user_id}_{int(time.time())}_{idx_num}")
            if not dl_path:
                return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Media download failed! Dobara bhejein.')}</b>", back_btn)
            photos = state.setdefault("photos", [])
            photos.append(dl_path)
            caption_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
            if caption_text:
                state["caption"] = caption_text
                state["entities"] = serialize_entities(getattr(event.message, "entities", None))
            cur_cap = state.get("caption", "")
            # Also save immediately so single-photo or multi-photo works seamlessly
            cursor.execute(
                "UPDATE users SET fwd_msg_mode = 'photo', fwd_msg_text = ?, fwd_msg_entities = ?, fwd_msg_photo = ? WHERE user_id = ?",
                (cur_cap, state.get("entities", "[]"), json.dumps(photos), user_id),
            )
            conn.commit()
            return await send_panel(
                event.chat_id,
                f"{E_CHECK} <b>{b_text(f'Photo #{len(photos)} Added!')}</b> {E_SPARK}\n\n"
                f"<blockquote>"
                f"<b>{b_text('Total Photos Attached')}:</b> <code>{len(photos)} (Unlimited)</code>\n"
                f"<b>{b_text('Caption / Text')}:</b> {cur_cap or b_text('None (Send more photos or text, then tap Save & Continue)')}\n\n"
                f"<i>{b_text('Aur photos ya text bhej sakte hain, ya Done dabakar aage badhein:')}</i>"
                f"</blockquote>",
                [
                    [c_btn(b_text(f"Save & Continue ({len(photos)} Photos)"), callback_data="fwd_photos_done", style="green", icon_emoji_id="5206607081334906820")],
                    [c_btn(b_text("Cancel"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
                ],
            )
        # If user already uploaded photos and now sends text caption separately:
        if state.get("photos") and (event.raw_text or "").strip():
            caption_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
            ent_json = serialize_entities(getattr(event.message, "entities", None))
            state["caption"] = caption_text
            state["entities"] = ent_json
            photos = state["photos"]
            cursor.execute(
                "UPDATE users SET fwd_msg_mode = 'photo', fwd_msg_text = ?, fwd_msg_entities = ?, fwd_msg_photo = ? WHERE user_id = ?",
                (caption_text, ent_json, json.dumps(photos), user_id),
            )
            conn.commit()
            return await send_panel(
                event.chat_id,
                f"{E_CHECK} <b>{b_text('Caption Added With Photos!')}</b>\n\n"
                f"<blockquote><b>{b_text('Photos')}:</b> <code>{len(photos)}</code> | <b>{b_text('Text')}:</b> {caption_text}</blockquote>",
                [
                    [c_btn(b_text(f"Save & Continue ({len(photos)} Photos)"), callback_data="fwd_photos_done", style="green", icon_emoji_id="5206607081334906820")],
                    [c_btn(b_text("Cancel"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
                ],
            )

        raw = (event.raw_text or "").strip()
        link_match = re.match(r"https?://t\.me/([a-zA-Z0-9_]+)/(\d+)", raw)
        if link_match:
            ch_user, p_msg_id = link_match.group(1), link_match.group(2)
            cursor.execute(
                "UPDATE users SET fwd_msg_mode = 'link', fwd_msg_text = ?, fwd_msg_entities = '[]', fwd_msg_photo = NULL WHERE user_id = ?",
                (f"{ch_user}|{p_msg_id}", user_id),
            )
            conn.commit()
            user_states[user_id] = {"step": "wait_fwd_count"}
            return await send_panel(
                event.chat_id,
                f"{E_CHECK} <b>{b_text('Forward Post Link Saved!')}</b>\n\n"
                f"<blockquote><b>{b_text('Link')}:</b> <code>{raw}</code>\n\n"
                f"<b>{b_text('Step 2: Kitne DMs ko bhejna hai select karein ya Custom button dabayein:')}</b></blockquote>",
                get_fwd_count_buttons(),
            )

        styled_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
        if not styled_text:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Khali message save nahi hoga! Text, Photo/Video ya Post Link bhejein.')}</b>", back_btn)
        ent_json = serialize_entities(getattr(event.message, "entities", None))
        cursor.execute(
            "UPDATE users SET fwd_msg_mode = 'text', fwd_msg_text = ?, fwd_msg_entities = ?, fwd_msg_photo = NULL WHERE user_id = ?",
            (styled_text, ent_json, user_id),
        )
        conn.commit()
        user_states[user_id] = {"step": "wait_fwd_count"}
        return await send_panel(
            event.chat_id,
            f"{E_CHECK} <b>{b_text('Forward Message Saved!')}</b>\n\n"
            f"<blockquote><b>{b_text('Saved Message')}:</b>\n{styled_text}\n\n"
            f"<b>{b_text('Ab kitne numbers / DMs ko bhejna hai wo select karein ya number type karein:')}</b></blockquote>",
            get_fwd_count_buttons(),
        )

    elif step in ("adm_wait_add_fs_channel", "adm_wait_fs_channel") and is_admin(user_id):
        raw_line = (event.raw_text or "").strip()
        parts = raw_line.split()
        if not parts:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid channel username ya ID bhejein!')}</b>", fs_back_btn)
        ch_ref = parts[0].strip()
        inv_link = parts[1].strip() if len(parts) > 1 else ""
        if not inv_link:
            if ch_ref.startswith("http"):
                inv_link = ch_ref
            else:
                inv_link = f"https://t.me/{ch_ref.lstrip('@')}"
        title = ch_ref
        try:
            chat_lookup = ch_ref
            if chat_lookup.startswith("https://t.me/") and "/+" not in chat_lookup:
                chat_lookup = "@" + chat_lookup.split("https://t.me/")[1].split("/")[0]
            info_res = await bot_api("getChat", {"chat_id": chat_lookup})
            if info_res.get("ok"):
                title = info_res.get("result", {}).get("title") or ch_ref
        except Exception:
            pass
        cursor.execute(
            "INSERT OR REPLACE INTO force_channels (channel_ref, invite_link, title) VALUES (?, ?, ?)",
            (ch_ref, inv_link, title),
        )
        set_setting("force_sub_enabled", "1")
        conn.commit()
        user_states.pop(user_id, None)
        return await send_panel(
            event.chat_id,
            f"{E_CHECK} <b>{b_text('Force Join Channel Added!')}</b>\n\n"
            f"<blockquote>"
            f"• <b>{b_text('Channel')}:</b> <code>{title}</code> ({ch_ref})\n"
            f"• <b>{b_text('Link')}:</b> <code>{inv_link}</code>\n"
            f"• <b>{b_text('Total Channels')}:</b> <code>{len(get_force_channels())}</code>"
            f"</blockquote>",
            [
                [c_btn(b_text("+ Add More Channel"), callback_data="adm_add_fs_channel", style="green", icon_emoji_id="5447410659077661506")],
                [c_btn(b_text("Back To Force Join"), callback_data="adm_force_sub_menu", style="blue", icon_emoji_id="5341715473882955310")],
            ],
        )

    elif step == "wait_deposit_utr":
        utr = (event.raw_text or "").strip()
        if len(utr) < 8 or not utr.isalnum():
            return await send_panel(event.chat_id, f"<b>{b_text('Invalid UTR! Valid UTR enter karein.')}</b>")

        cursor.execute("SELECT id FROM deposits WHERE utr = ?", (utr,))
        if cursor.fetchone():
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('UTR Already Submitted!')}</b>", back_btn)

        plan_key = state["plan_key"]
        amt = state["amount"]
        cursor.execute(
            "INSERT INTO deposits (user_id, plan_key, amount, utr, status) VALUES (?, ?, ?, ?, 'pending')",
            (user_id, plan_key, amt, utr),
        )
        dep_id = cursor.lastrowid
        conn.commit()
        user_states.pop(user_id, None)

        await send_panel(
            event.chat_id,
            f"{E_CHECK} <b>{b_text('UTR Submitted')}</b>\n\n"
            f"<blockquote>🧾 <b>UTR:</b> <code>{utr}</code>\n💰 <b>Amount:</b> <code>₹{amt:.2f}</code></blockquote>",
            back_btn,
        )

        admin_kb = [
            [c_btn(b_text("Approve", icon_emoji_id="5206607081334906820"), callback_data=f"adm_appr_dep_{dep_id}", style="green"), c_btn(b_text("Reject", icon_emoji_id="5210952531676504517"), callback_data=f"adm_rej_dep_{dep_id}", style="red")],
        ]
        admin_alert = (
            f"🔔 <b>{b_text('NEW DEPOSIT REQUEST')}</b>\n\n"
            f"<blockquote>🆔 <b>ID:</b> <code>#{dep_id}</code>\n👤 <b>User:</b> <code>{user_id}</code>\n"
            f"👑 <b>Plan:</b> <code>{plan_key}</code>\n💵 <b>Amount:</b> <code>₹{amt:.2f}</code>\n🧾 <b>UTR:</b> <code>{utr}</code></blockquote>"
        )
        db_adm_rows = conn.execute("SELECT user_id FROM users WHERE is_admin_db = 1").fetchall()
        notify_admins = set(ADMIN_IDS) | {r[0] for r in db_adm_rows}
        for a_id in notify_admins:
            try:
                await send_panel(a_id, admin_alert, admin_kb)
            except Exception:
                pass
        return

    elif step == "wait_promo_code":
        code_str = (event.raw_text or "").strip().upper()
        cursor.execute("SELECT days, cash, max_uses, used_count FROM promocodes WHERE code = ?", (code_str,))
        row = cursor.fetchone()
        if not row:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Invalid Promo Code!')}</b>", back_btn)
        days, cash, max_uses, used_count = row
        if used_count >= max_uses:
            return await send_panel(event.chat_id, f"<b>{b_text('Promo limit reached!')}</b>", back_btn)

        cursor.execute("SELECT 1 FROM promo_claims WHERE user_id = ? AND code = ?", (user_id, code_str))
        if cursor.fetchone():
            return await send_panel(event.chat_id, f"<b>{b_text('Already redeemed!')}</b>", back_btn)

        cursor.execute("INSERT INTO promo_claims (user_id, code) VALUES (?, ?)", (user_id, code_str))
        cursor.execute("UPDATE promocodes SET used_count = used_count + 1 WHERE code = ?", (code_str,))
        if cash > 0:
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (cash, user_id))
        conn.commit()
        if days > 0:
            add_premium_days(user_id, days)
            await sync_autoreply_clients(user_id)

        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text(f'Promo Redeemed: +{days}d / +₹{cash:.0f}')}</b>", back_btn)

    elif step == "adm_wait_add_bal" and is_admin(user_id):
        parts = (event.raw_text or "").strip().split()
        if len(parts) < 2:
            return await send_panel(event.chat_id, "Format: USER_ID AMOUNT", adm_back_btn)
        try:
            tid, amt = int(parts[0]), float(parts[1])
            if amt < 0:
                raise ValueError()
        except ValueError:
            return await send_panel(event.chat_id, "Valid Format: USER_ID AMOUNT (numbers)", adm_back_btn)
        get_user(tid)
        cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amt, tid))
        conn.commit()
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text(f'Added ₹{amt:.2f} to {tid}')}</b>", adm_back_btn)

    elif step == "adm_wait_rem_bal" and is_admin(user_id):
        parts = (event.raw_text or "").strip().split()
        if len(parts) < 2:
            return await send_panel(event.chat_id, "Format: USER_ID AMOUNT", adm_back_btn)
        try:
            tid, amt = int(parts[0]), float(parts[1])
            if amt < 0:
                raise ValueError()
        except ValueError:
            return await send_panel(event.chat_id, "Valid Format: USER_ID AMOUNT (numbers)", adm_back_btn)
        u_t = get_user(tid)
        cursor.execute("UPDATE users SET balance = ? WHERE user_id = ?", (max(0.0, u_t["balance"] - amt), tid))
        conn.commit()
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text(f'Deducted ₹{amt:.2f} from {tid}')}</b>", adm_back_btn)

    elif step == "adm_wait_give_prem" and is_admin(user_id):
        parts = (event.raw_text or "").strip().split()
        if len(parts) < 2:
            return await send_panel(event.chat_id, "Format: USER_ID DAYS", adm_back_btn)
        try:
            tid, days = int(parts[0]), float(parts[1])
            if days <= 0:
                raise ValueError()
        except ValueError:
            return await send_panel(event.chat_id, "Valid Format: USER_ID DAYS (numbers)", adm_back_btn)
        get_user(tid)
        add_premium_days(tid, days)
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text(f'Added {days}d premium to {tid}')}</b>", adm_back_btn)

    elif step == "adm_wait_rem_prem" and is_admin(user_id):
        try:
            tid = int((event.raw_text or "").strip())
        except ValueError:
            return await send_panel(event.chat_id, "Valid numeric USER_ID enter karein!", adm_back_btn)
        cursor.execute("UPDATE users SET premium_until = 0, status = 0 WHERE user_id = ?", (tid,))
        conn.commit()
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text(f'Removed premium from {tid}')}</b>", adm_back_btn)

    elif step == "adm_wait_create_promo" and is_admin(user_id):
        parts = (event.raw_text or "").strip().split()
        if len(parts) < 4:
            return await send_panel(event.chat_id, "Format: CODE DAYS CASH MAX_USES", adm_back_btn)
        try:
            code_u = parts[0].upper()
            p_days = int(parts[1])
            p_cash = float(parts[2])
            p_uses = int(parts[3])
            if p_days < 0 or p_cash < 0 or p_uses < 1:
                raise ValueError()
        except ValueError:
            return await send_panel(event.chat_id, "Valid Format: CODE DAYS CASH MAX_USES (numbers >= 0, MAX_USES >= 1)", adm_back_btn)
        cursor.execute(
            "INSERT OR REPLACE INTO promocodes (code, days, cash, max_uses, used_count) VALUES (?, ?, ?, ?, 0)",
            (code_u, p_days, p_cash, p_uses),
        )
        conn.commit()
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Promo Created')}:</b> <code>{html.escape(code_u)}</code>", adm_back_btn)

    elif step == "adm_wait_check_user" and is_admin(user_id):
        try:
            tid = int((event.raw_text or "").strip())
        except ValueError:
            return await send_panel(event.chat_id, "Valid numeric USER_ID enter karein!", adm_back_btn)
        u_t = get_user(tid)
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"<b>User {tid}:</b> ₹{u_t['balance']:.2f} | {get_premium_status_text(tid)}", adm_back_btn)

    elif step == "adm_wait_broadcast" and is_admin(user_id):
        cursor.execute("SELECT user_id FROM users")
        all_uids = [r[0] for r in cursor.fetchall()]
        user_states.pop(user_id, None)
        for uid in all_uids:
            try:
                await bot.send_message(uid, event.message.message or "", formatting_entities=event.message.entities)
                await asyncio.sleep(0.08)
            except Exception:
                pass
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text(f'Broadcast sent to {len(all_uids)} users')}</b>", adm_back_btn)

    elif step == "wait_jr_link":
        link = (event.raw_text or "").strip()
        await send_panel(event.chat_id, f"{E_STAR} <b>{b_text('Scanning Join Requests...')}</b>")
        camp, err = await jr_resolve_target(user_id, link)
        if err or not camp:
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CROSS} <code>{err or 'fail'}</code>", [[c_btn(b_text("Try Again", icon_emoji_id="5447410659077661506"), callback_data="jr_panel", style="blue"), c_btn(b_text("Dashboard", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")]])
        accs = get_accounts(user_id)
        row = next((a for a in accs if a[0] == camp.get("acc_id")), None)
        real_pending = int(camp.get("pending") or 0)
        stats = {"total": real_pending, "premium": 0, "online": 0, "recent": 0, "non_premium": 0}
        if row:
            cl = await ensure_account_client_jr(user_id, row[0], row[1], row[2])
            if cl:
                users = await jr_fetch_pending(cl, camp["chat_id"], limit=3000)
                sample_stats = jr_analyze_users(users)
                stats["total"] = max(real_pending, sample_stats.get("total", 0))
                stats["premium"] = sample_stats.get("premium", 0)
                stats["online"] = sample_stats.get("online", 0)
                stats["recent"] = sample_stats.get("recent", 0)
                stats["non_premium"] = sample_stats.get("non_premium", 0)
                camp["pending"] = stats["total"]
                camp["_cached_users"] = users

        u = get_user(user_id)
        old_msg = (u.get("jr_reply_text") or "").strip()
        user_states[user_id] = {"step": "wait_jr_text"}
        txt = (
            f"{E_CHECK} <b>{b_text('CHANNEL SCANNED SUCCESSFULLY!')}</b> {E_SPARK}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{camp['title']}</code>\n"
            f"{E_USER} <b>{b_text('Total Pending')}:</b> <code>{stats['total']}</code>\n"
            f"{E_CROWN} <b>{b_text('Premium Users')}:</b> <code>{stats['premium']}</code> | <b>{b_text('Non-Premium')}:</b> <code>{stats['non_premium']}</code>\n"
            f"{E_FIRE} <b>{b_text('Online')}:</b> <code>{stats['online']}</code> | <b>{b_text('Recently')}:</b> <code>{stats['recent']}</code>\n\n"
            f"<b>{b_text('Step 2: Ab Join Request DM Message bhejein:')}</b>\n"
            f"<i>{b_text('Tip: {first_name}, {username}, {user_id} use kar sakte hain')}</i>"
            f"</blockquote>"
        )
        btns = [
            [c_btn(b_text("Use Saved Messages", icon_emoji_id="5206607081334906820"), callback_data="jr_saved_mode", style="green", icon_emoji_id="5206607081334906820")],
        ]
        if old_msg:
            btns.append([c_btn(b_text("Use Previous Message", icon_emoji_id="5206607081334906820"), callback_data="jr_use_prev_msg", style="blue", icon_emoji_id="5206607081334906820")])
        btns.append([c_btn(b_text("Cancel", icon_emoji_id="5210952531676504517"), callback_data="back_home", style="red")])
        return await send_panel(event.chat_id, txt, btns)

    elif step == "wait_jr_limit":
        if not has_premium(user_id):
            user_states.pop(user_id, None)
            return await send_panel(
                event.chat_id,
                f"{E_LOCK} <b>{b_text('VIP ONLY')}</b>\n\nSirf Premium users Join Request use kar sakte hain.",
                [[c_btn(b_text("Buy Premium", icon_emoji_id="5427009714745517609"), callback_data="premium_menu", style="green"), c_btn(b_text("Dashboard", icon_emoji_id="5206607081334906820"), callback_data="back_home", style="red")]],
            )
        raw = (event.raw_text or "").strip()
        if not raw.isdigit() or int(raw) < 1:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejo')}</b> (e.g. 100 / 500 / 2000 / 10000)")
        limit = int(raw)
        if limit > 100000:
            limit = 100000
        camp = jr_campaigns.setdefault(user_id, {})
        camp["limit"] = limit
        user_states.pop(user_id, None)
        txt = (
            f"{E_GEAR} <b>{b_text('STEP 4: SELECT AUDIENCE FILTER')}</b> {E_CROWN}\n\n"
            f"<blockquote>"
            f"{E_BELL} <b>{b_text('Channel')}:</b> <code>{camp.get('title', 'Target')}</code>\n"
            f"{E_STAR} <b>{b_text('Members Limit')}:</b> <code>{limit}</code>\n\n"
            f"{b_text('Kis type ke users ko bhejna hai choose karein:')}</blockquote>"
        )
        return await send_panel(event.chat_id, txt, get_jr_filter_buttons())

    elif step == "wait_jr_text":
        has_real_media = bool(event.photo or event.video or event.document or event.gif or event.sticker)
        if has_real_media:
            idx_num = len(state.get("photos", [])) + 1
            dl_path = await event.download_media(file=f"{MEDIA_DIR}/jr_{user_id}_{int(time.time())}_{idx_num}")
            if not dl_path:
                return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Media download failed! Dobara bhejein.')}</b>", back_btn)
            photos = state.setdefault("photos", [])
            photos.append(dl_path)
            caption_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
            if caption_text:
                state["caption"] = caption_text
                state["entities"] = serialize_entities(getattr(event.message, "entities", None))
            cur_cap = state.get("caption", "")
            cursor.execute(
                "UPDATE users SET jr_msg_mode = 'photo', jr_reply_text = ?, jr_entities = ?, jr_msg_photo = ? WHERE user_id = ?",
                (cur_cap, state.get("entities", "[]"), json.dumps(photos), user_id),
            )
            conn.commit()
            return await send_panel(
                event.chat_id,
                f"{E_CHECK} <b>{b_text(f'JR Photo #{len(photos)} Added!')}</b> {E_SPARK}\n\n"
                f"<blockquote>"
                f"<b>{b_text('Total Photos')}:</b> <code>{len(photos)} (Unlimited)</code>\n"
                f"<b>{b_text('Text / Caption')}:</b> {cur_cap or b_text('Send more photos or text, then tap Save & Continue')}\n\n"
                f"<i>{b_text('Variables supported: {first_name}, {username}, {user_id}')}</i>"
                f"</blockquote>",
                [
                    [c_btn(b_text(f"Save & Continue ({len(photos)} Photos)"), callback_data="jr_photos_done", style="green", icon_emoji_id="5206607081334906820")],
                    [c_btn(b_text("Cancel"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
                ],
            )
        if state.get("photos") and (event.raw_text or "").strip():
            caption_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
            ent_json = serialize_entities(getattr(event.message, "entities", None))
            state["caption"] = caption_text
            state["entities"] = ent_json
            photos = state["photos"]
            cursor.execute(
                "UPDATE users SET jr_msg_mode = 'photo', jr_reply_text = ?, jr_entities = ?, jr_msg_photo = ? WHERE user_id = ?",
                (caption_text, ent_json, json.dumps(photos), user_id),
            )
            conn.commit()
            return await send_panel(
                event.chat_id,
                f"{E_CHECK} <b>{b_text('Caption Added With JR Photos!')}</b>\n\n"
                f"<blockquote><b>{b_text('Photos')}:</b> <code>{len(photos)}</code> | <b>{b_text('Text')}:</b> {caption_text}</blockquote>",
                [
                    [c_btn(b_text(f"Save & Continue ({len(photos)} Photos)"), callback_data="jr_photos_done", style="green", icon_emoji_id="5206607081334906820")],
                    [c_btn(b_text("Cancel"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
                ],
            )

        raw = (event.raw_text or "").strip()
        link_match = re.match(r"https?://t\.me/([a-zA-Z0-9_]+)/(\d+)", raw)
        if link_match:
            ch_user, p_msg_id = link_match.group(1), link_match.group(2)
            cursor.execute(
                "UPDATE users SET jr_msg_mode = 'link', jr_reply_text = ?, jr_entities = '[]', jr_msg_photo = NULL WHERE user_id = ?",
                (f"{ch_user}|{p_msg_id}", user_id),
            )
            conn.commit()
            user_states[user_id] = {"step": "wait_jr_limit"}
            return await send_panel(
                event.chat_id,
                f"{E_CHECK} <b>{b_text('Join Request Post Link Saved!')}</b>\n\n"
                f"<blockquote><b>{b_text('Link')}:</b> <code>{raw}</code>\n\n"
                f"<b>{b_text('Step 3: Kitne members ko forward bhejna hai wo select karein ya Custom button dabayein:')}</b></blockquote>",
                get_jr_limit_buttons(),
            )

        styled_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
        if not styled_text:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Khali message save nahi hoga! Text, Photo/Video ya Post Link bhejein.')}</b>", back_btn)
        ent_json = serialize_entities(getattr(event.message, "entities", None))
        cursor.execute(
            "UPDATE users SET jr_msg_mode = 'text', jr_reply_text = ?, jr_entities = ?, jr_msg_photo = NULL WHERE user_id = ?",
            (styled_text, ent_json, user_id),
        )
        conn.commit()
        user_states[user_id] = {"step": "wait_jr_limit"}
        return await send_panel(
            event.chat_id,
            f"{E_CHECK} <b>{b_text('Join Request Message Saved!')}</b>\n\n"
            f"<blockquote><b>{b_text('Saved Message')}:</b>\n{styled_text}\n\n"
            f"<b>{b_text('Step 3: Kitne members ko DM bhejna hai wo select karein ya Custom button dabayein:')}</b></blockquote>",
            get_jr_limit_buttons(),
        )

    elif step == "adm_wait_upi_id" and is_admin(user_id):
        val = (event.raw_text or "").strip()
        if not val or len(val) < 3:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid UPI ID bhejo')}</b>")
        set_setting("upi_id", val)
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('UPI ID Set')}:</b> <code>{val}</code>", [[c_btn(b_text("Admin", icon_emoji_id="5368324170671202286"), callback_data="admin_panel", style="blue")]])

    elif step == "adm_wait_upi_name" and is_admin(user_id):
        val = (event.raw_text or "").strip()
        if not val:
            return await send_panel(event.chat_id, f"<b>{b_text('Name bhejo')}</b>")
        set_setting("upi_name", val)
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('UPI Name Set')}:</b> <code>{val}</code>", [[c_btn(b_text("Admin", icon_emoji_id="5368324170671202286"), callback_data="admin_panel", style="blue")]])

    elif step == "adm_wait_support" and is_admin(user_id):
        val = (event.raw_text or "").strip().replace("https://t.me/", "")
        if not val.startswith("@"):
            val = "@" + val.lstrip("@")
        set_setting("support_user", val)
        user_states.pop(user_id, None)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Support Set')}:</b> <code>{val}</code>", [[c_btn(b_text("Admin", icon_emoji_id="5368324170671202286"), callback_data="admin_panel", style="blue")]])

    elif step == "adm_wait_ref_bonus" and is_admin(user_id):
        try:
            val = float((event.raw_text or "").strip())
            if val < 0:
                raise ValueError()
            set_setting("referral_bonus", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Refer Bonus Set')}:</b> <code>₹{val}</code>", [[c_btn(b_text("Admin", icon_emoji_id="5368324170671202286"), callback_data="admin_panel", style="blue")]])
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejo')}</b>")

    elif step == "adm_wait_jr_free_limit" and is_admin(user_id):
        try:
            val = int((event.raw_text or "").strip())
            if val < 1:
                raise ValueError()
            set_setting("jr_free_limit", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('JR Limit Set')}:</b> <code>{val}</code>", [[c_btn(b_text("Admin", icon_emoji_id="5368324170671202286"), callback_data="admin_panel", style="blue")]])
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejo')}</b>")

    elif step == "adm_wait_jr_speed" and is_admin(user_id):
        try:
            val = float((event.raw_text or "").strip())
            if val < 0:
                raise ValueError()
            set_setting("jr_send_delay", str(val))
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('JR Delay Set')}:</b> <code>{val}s</code>", [[c_btn(b_text("Admin", icon_emoji_id="5368324170671202286"), callback_data="admin_panel", style="blue")]])
        except Exception:
            return await send_panel(event.chat_id, f"<b>{b_text('Valid number bhejo')}</b>")

    elif step == "wait_ad":
        if event.photo or event.video or event.document:
            idx_num = len(state.get("photos", [])) + 1
            file_path = await event.download_media(file=f"{MEDIA_DIR}/ad_{user_id}_{int(time.time())}_{idx_num}")
            if not file_path:
                return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Media download failed! Dobara bhejein.')}</b>", back_btn)
            photos = state.setdefault("photos", [])
            photos.append(file_path)
            caption_text = (event.message.message or "").strip()
            if caption_text:
                state["caption"] = caption_text
                state["entities"] = serialize_entities(event.message.entities)
            cur_cap = state.get("caption", DEFAULT_AD)
            cursor.execute(
                "UPDATE users SET ad_mode = 'photo', ad_content = ?, ad_entities = ?, ad_photo = ? WHERE user_id = ?",
                (cur_cap, state.get("entities", "[]"), json.dumps(photos), user_id),
            )
            conn.commit()
            return await send_panel(
                event.chat_id,
                f"{E_CHECK} <b>{b_text(f'Group Ad Photo #{len(photos)} Added!')}</b> {E_SPARK}\n\n"
                f"<blockquote>"
                f"<b>{b_text('Total Photos')}:</b> <code>{len(photos)} (Unlimited)</code>\n"
                f"<b>{b_text('Ad Text')}:</b> {cur_cap}\n\n"
                f"<i>{b_text('Aur photos ya text bhej sakte hain, ya Save Group Ad dabayein:')}</i>"
                f"</blockquote>",
                [
                    [c_btn(b_text(f"Save Group Ad ({len(photos)} Photos)"), callback_data="ad_photos_done", style="green", icon_emoji_id="5206607081334906820")],
                    [c_btn(b_text("Cancel"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
                ],
            )
        if state.get("photos") and (event.raw_text or "").strip():
            caption_text = (event.message.message or event.raw_text or "").strip()
            ent_json = serialize_entities(event.message.entities)
            state["caption"] = caption_text
            state["entities"] = ent_json
            photos = state["photos"]
            cursor.execute(
                "UPDATE users SET ad_mode = 'photo', ad_content = ?, ad_entities = ?, ad_photo = ? WHERE user_id = ?",
                (caption_text, ent_json, json.dumps(photos), user_id),
            )
            conn.commit()
            return await send_panel(
                event.chat_id,
                f"{E_CHECK} <b>{b_text('Ad Caption Added With Photos!')}</b>\n\n"
                f"<blockquote><b>{b_text('Photos')}:</b> <code>{len(photos)}</code> | <b>{b_text('Text')}:</b> {caption_text}</blockquote>",
                [
                    [c_btn(b_text(f"Save Group Ad ({len(photos)} Photos)"), callback_data="ad_photos_done", style="green", icon_emoji_id="5206607081334906820")],
                    [c_btn(b_text("Cancel"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
                ],
            )

        raw = (event.raw_text or "").strip()
        link_match = re.match(r"https?://t\.me/([a-zA-Z0-9_]+)/(\d+)", raw)
        if link_match:
            ch_user, p_msg_id = link_match.group(1), link_match.group(2)
            cursor.execute(
                "UPDATE users SET ad_mode = 'link', ad_content = ?, ad_entities = '[]', ad_photo = NULL WHERE user_id = ?",
                (f"{ch_user}|{p_msg_id}", user_id),
            )
            conn.commit()
            user_states.pop(user_id, None)
            return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Post Link Saved')}</b>", back_btn)

        styled_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
        if not styled_text:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Khali message save nahi hoga! Text, Photo/Video ya Post Link bhejein.')}</b>", back_btn)
        ent_json = serialize_entities(getattr(event.message, "entities", None))
        cursor.execute(
            "UPDATE users SET ad_mode = 'text', ad_content = ?, ad_entities = ?, ad_photo = NULL WHERE user_id = ?",
            (styled_text, ent_json, user_id),
        )
        conn.commit()
        user_states.pop(user_id, None)
        ad_next_btns = [
            [
                c_btn(b_text("Start Group Ads Now"), callback_data="start_ads", style="green", icon_emoji_id="5445284980978621387"),
                c_btn(b_text("Set Ads Timing"), callback_data="set_interval", style="blue", icon_emoji_id="5454182070156794055"),
            ],
            [c_btn(b_text("Back To Dashboard"), callback_data="back_home", style="red", icon_emoji_id="5210952531676504517")],
        ]
        return await send_panel(
            event.chat_id,
            f"{E_CHECK} <b>{b_text('GC Message Saved!')}</b>\n\n"
            f"<blockquote><b>{b_text('Next Step: Start Group Ads Now par click karein ya Timing set karein:')}</b></blockquote>",
            ad_next_btns,
        )

    elif step == "wait_dm_text":
        styled_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
        if not styled_text:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Khali text save nahi hoga! Valid text reply bhejein.')}</b>", back_btn)
        ent_json = serialize_entities(getattr(event.message, "entities", None))
        cursor.execute(
            "UPDATE users SET dm_reply_text = ?, dm_entities = ? WHERE user_id = ?",
            (styled_text, ent_json, user_id),
        )
        conn.commit()
        user_states.pop(user_id, None)
        await sync_autoreply_clients(user_id)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('DM Reply Saved')}</b>", back_btn)

    elif step == "wait_gc_text":
        styled_text = (getattr(event.message, "message", None) or event.raw_text or "").strip()
        if not styled_text:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Khali text save nahi hoga! Valid text reply bhejein.')}</b>", back_btn)
        ent_json = serialize_entities(getattr(event.message, "entities", None))
        cursor.execute(
            "UPDATE users SET gc_reply_text = ?, gc_entities = ? WHERE user_id = ?",
            (styled_text, ent_json, user_id),
        )
        conn.commit()
        user_states.pop(user_id, None)
        await sync_autoreply_clients(user_id)
        return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('GC Reply Saved')}</b>", back_btn)

    elif step == "wait_phone":
        val = (event.raw_text or "").strip()
        if not val:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Valid Phone Number (+91...) ya Session String bhejein!')}</b>", back_btn)
        if len(val) > 50:
            temp = None
            try:
                temp = TelegramClient(StringSession(val), API_ID, API_HASH)
                await temp.connect()
                if not await temp.is_user_authorized():
                    user_states.pop(user_id, None)
                    return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Session string expired ya unauthorized hai!')}</b>", back_btn)
                me = await temp.get_me()
                phone = f"+{me.phone}" if getattr(me, "phone", None) else (getattr(me, "first_name", None) or f"User_{user_id}")
                _save_user_account(user_id, phone, val)
                user_states.pop(user_id, None)
                await sync_autoreply_clients(user_id)
                return await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Account Hosted')}:</b> <code>{html.escape(str(phone))}</code>", back_btn)
            except Exception as e:
                return await send_panel(event.chat_id, f"{E_CROSS} <code>{html.escape(str(e))}</code>", back_btn)
            finally:
                if temp:
                    try:
                        await temp.disconnect()
                    except Exception:
                        pass

        client = None
        try:
            client = TelegramClient(StringSession(), API_ID, API_HASH)
            await client.connect()
            sent = await client.send_code_request(val)
            user_states[user_id] = {
                "step": "wait_otp",
                "phone": val,
                "client": client,
                "hash": sent.phone_code_hash,
                "otp_buffer": "",
            }
            await send_panel(event.chat_id, format_otp_screen(val, ""), get_otp_keypad())
        except Exception as e:
            if client:
                try:
                    await client.disconnect()
                except Exception:
                    pass
            user_states.pop(user_id, None)
            await send_panel(event.chat_id, f"{E_CROSS} <code>{html.escape(str(e))}</code>", back_btn)

    elif step == "wait_otp":
        otp = (event.raw_text or "").replace(" ", "").strip()
        if not otp or not otp.isdigit() or len(otp) < 5:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Valid 5-digit numeric OTP enter karein!')}</b>", get_otp_keypad())
        state["otp_buffer"] = otp
        await complete_otp_login(event.chat_id, user_id)

    elif step == "wait_2fa":
        pwd = (event.raw_text or "").strip()
        if not pwd:
            return await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Valid 2FA password enter karein!')}</b>", back_btn)
        client, phone = state["client"], state["phone"]
        try:
            await client.sign_in(password=pwd)
            sess = client.session.save()
            await client.disconnect()
            _save_user_account(user_id, phone, sess)
            user_states.pop(user_id, None)
            await sync_autoreply_clients(user_id)
            await send_panel(event.chat_id, f"{E_CHECK} <b>{b_text('Account Hosted')}:</b> <code>{html.escape(str(phone))}</code>", back_btn)
        except PasswordHashInvalidError:
            await send_panel(event.chat_id, f"{E_CROSS} <b>{b_text('Galat 2FA Password! Dubara sahi password bhejein:')}</b>", back_btn)
        except Exception as e:
            try:
                await client.disconnect()
            except Exception:
                pass
            user_states.pop(user_id, None)
            await send_panel(event.chat_id, f"{E_CROSS} <code>{html.escape(str(e))}</code>", back_btn)


# ================= RUNNER =================
async def main():
    global BOT_USERNAME
    if not API_ID or not str(API_HASH).strip() or not str(BOT_TOKEN).strip() or ":" not in str(BOT_TOKEN):
        print("[!] Configuration missing: Set API_ID, API_HASH, and BOT_TOKEN in shadowdms.py (lines 43-45) or env vars.")
        raise SystemExit(1)
    try:
        for (adm_uid,) in conn.execute("SELECT user_id FROM users WHERE is_admin_db = 1").fetchall():
            if adm_uid not in ADMIN_IDS:
                ADMIN_IDS.append(adm_uid)
    except Exception:
        pass
    try:
        await bot.start(bot_token=BOT_TOKEN)
    except Exception as e:
        print(f"[!] Bot start failed: {e}")
        for ext in (".session", ".session-journal"):
            p = _BOT_SESSION + ext
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass
        try:
            await bot.start(bot_token=BOT_TOKEN)
        except Exception as e2:
            print(f"[!] Bot retry failed (check API_ID / API_HASH / BOT_TOKEN): {e2}")
            raise SystemExit(1)

    me = await bot.get_me()
    BOT_USERNAME = me.username or "Bot"
    print(f"[OK] Logged in as @{BOT_USERNAME} (id={me.id})")

    try:
        await bot_api(
            "setMyCommands",
            {
                "commands": [
                    {"command": "start", "description": "Open Dashboard / Menu"},
                    {"command": "help", "description": "Help & Support"},
                ]
            },
        )
        await sync_menu_button()
    except Exception as e:
        print("setMyCommands / menu_button:", e)

    for (uid,) in conn.execute("SELECT DISTINCT user_id FROM accounts").fetchall():
        try:
            await sync_autoreply_clients(uid)
        except Exception as e:
            print(f"sync {uid}:", e)

    print(f"Bot (@{BOT_USERNAME}) is running successfully!")
    await bot.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
