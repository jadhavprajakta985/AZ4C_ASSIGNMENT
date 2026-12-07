"""
Basket Lane Support Agent — Web UI
Run:  python app.py
Then open http://localhost:5000
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request

from support.agent import handle
from support.tools import ToolBox

app = Flask(__name__)
app.secret_key = os.urandom(24)

DATA = Path(__file__).resolve().parent / "data"

_sessions: dict[str, dict] = {}
_lock = threading.Lock()

# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Basket Lane Support</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{
  --brand:#f97316;--brand-d:#ea580c;--bg:#f8fafc;--surface:#fff;
  --border:#e2e8f0;--text:#1e293b;--muted:#64748b;
  --bot-bg:#f1f5f9;--green:#22c55e;--red:#ef4444;
}
body{font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--text);height:100vh;display:flex;flex-direction:column}

header{background:var(--brand);color:#fff;padding:14px 24px;display:flex;align-items:center;gap:12px;box-shadow:0 2px 8px rgba(0,0,0,.15);flex-shrink:0}
.logo{font-size:1.5rem;font-weight:800}
.sub{font-size:.85rem;opacity:.85}
.onlinedot{width:10px;height:10px;border-radius:50%;background:#bbf7d0;margin-left:auto;animation:pulse 2s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.4}}

.layout{display:flex;flex:1;overflow:hidden}

aside{width:290px;background:var(--surface);border-right:1px solid var(--border);display:flex;flex-direction:column;flex-shrink:0;padding:16px 12px;gap:8px}
aside label{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
#sel{width:100%;padding:9px 10px;border:1px solid var(--border);border-radius:8px;font-size:.88rem;background:var(--bg);cursor:pointer}
#sel:focus{outline:2px solid var(--brand)}
#startBtn{width:100%;padding:10px;background:var(--brand);color:#fff;border:none;border-radius:8px;font-size:.9rem;font-weight:600;cursor:pointer}
#startBtn:hover{background:var(--brand-d)}
#newBtn{width:100%;padding:8px;background:transparent;color:var(--muted);border:1px solid var(--border);border-radius:8px;font-size:.82rem;cursor:pointer;display:none}
#newBtn:hover{border-color:var(--brand);color:var(--brand)}
hr{border:none;border-top:1px solid var(--border);margin:4px 0}
.sec-title{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
#orderList{flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:8px}
.ocard{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:10px 12px;font-size:.82rem}
.ocard .oid{font-weight:700;color:var(--brand)}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:.7rem;font-weight:600;margin-top:4px}
.s-delivered{background:#dcfce7;color:#166534}
.s-shipped{background:#dbeafe;color:#1e40af}
.s-placed{background:#fef9c3;color:#854d0e}
.s-cancelled{background:#fee2e2;color:#991b1b}
.ocard .amt{color:var(--muted);margin-top:2px}
.hint{font-size:.78rem;color:var(--muted)}

main{flex:1;display:flex;flex-direction:column;overflow:hidden}
#chatWin{flex:1;overflow-y:auto;padding:24px 20px;display:flex;flex-direction:column;gap:14px}

.msg{display:flex;gap:10px;max-width:76%}
.msg.user{align-self:flex-end;flex-direction:row-reverse}
.msg.bot{align-self:flex-start}
.avatar{width:36px;height:36px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.1rem;flex-shrink:0}
.msg.user .avatar{background:var(--brand);color:#fff}
.msg.bot  .avatar{background:#e2e8f0}
.bubble{padding:10px 14px;border-radius:16px;line-height:1.55;font-size:.9rem;white-space:pre-wrap;word-break:break-word}
.msg.user .bubble{background:var(--brand);color:#fff;border-bottom-right-radius:4px}
.msg.bot  .bubble{background:var(--bot-bg);border-bottom-left-radius:4px}
.ts{font-size:.7rem;color:var(--muted);margin-top:4px;align-self:flex-end}
.msg.sys{align-self:center}
.msg.sys .bubble{background:#fef3c7;color:#92400e;border-radius:999px;font-size:.78rem;padding:4px 14px}

.typing .bubble{display:flex;gap:5px;align-items:center;padding:12px 16px}
.tdot{width:8px;height:8px;border-radius:50%;background:var(--muted);animation:bonce 1.2s infinite}
.tdot:nth-child(2){animation-delay:.2s}
.tdot:nth-child(3){animation-delay:.4s}
@keyframes bonce{0%,80%,100%{transform:translateY(0)}40%{transform:translateY(-6px)}}

#empty{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;color:var(--muted)}
#empty .eicon{font-size:3rem}

#approvalBox{background:#fff7ed;border-top:2px solid var(--brand);padding:14px 20px;display:none}
#approvalBox h4{font-size:.9rem;font-weight:700;color:var(--brand-d);margin-bottom:8px}
#approvalDetails{font-size:.85rem;line-height:1.6;margin-bottom:12px}
.appBtns{display:flex;gap:10px}
.appBtns button{flex:1;padding:10px;border:none;border-radius:8px;font-size:.9rem;font-weight:600;cursor:pointer}
#appOk{background:var(--green);color:#fff}
#appOk:hover{background:#16a34a}
#appNo{background:var(--red);color:#fff}
#appNo:hover{background:#dc2626}

#toolBar{display:none;margin:0 20px 8px;background:#0f172a;color:#94a3b8;font-size:.73rem;font-family:Consolas,monospace;padding:8px 12px;border-radius:8px;white-space:pre;overflow-x:auto;max-height:90px;overflow-y:auto}
.tn{color:#f97316}.tok{color:#4ade80}.terr{color:#f87171}

#inputBar{padding:14px 20px;background:var(--surface);border-top:1px solid var(--border);display:flex;gap:10px}
#msgIn{flex:1;padding:10px 14px;border:1px solid var(--border);border-radius:999px;font-size:.9rem;outline:none}
#msgIn:focus{border-color:var(--brand);box-shadow:0 0 0 2px #fed7aa}
#sendBtn{padding:10px 22px;background:var(--brand);color:#fff;border:none;border-radius:999px;font-size:.9rem;font-weight:600;cursor:pointer}
#sendBtn:hover{background:var(--brand-d)}
#sendBtn:disabled,#msgIn:disabled{opacity:.45;cursor:not-allowed}
</style>
</head>
<body>

<header>
  <div>
    <div class="logo">🛒 Basket Lane</div>
    <div class="sub">Customer Support</div>
  </div>
  <div class="onlinedot" title="Agent online"></div>
</header>

<div class="layout">
  <aside>
    <label for="sel">Sign in as</label>
    <select id="sel" onchange="onCustomerChange()">
      <option value="">— choose customer —</option>
      {% for c in customers %}
      <option value="{{ c.email }}">{{ c.name }}</option>
      {% endfor %}
    </select>
    <button id="startBtn" onclick="startChat()">Start chat</button>
    <button id="newBtn" onclick="resetChat()">↺ New conversation</button>
    <hr/>
    <div class="sec-title">Your orders</div>
    <div id="orderList"><p class="hint">Select a customer to see orders.</p></div>
  </aside>

  <main>
    <div id="chatWin">
      <div id="empty">
        <div class="eicon">💬</div>
        <p>Choose a customer and click <strong>Start chat</strong>.</p>
      </div>
    </div>

    <div id="approvalBox">
      <h4>⚠️ Refund approval required</h4>
      <div id="approvalDetails"></div>
      <div class="appBtns">
        <button id="appOk" onclick="decide(true)">✓ Approve refund</button>
        <button id="appNo" onclick="decide(false)">✗ Reject</button>
      </div>
    </div>

    <div id="toolBar"></div>

    <div id="inputBar">
      <input id="msgIn" type="text" placeholder="Choose a customer first…" disabled maxlength="500"
             onkeydown="if(event.key==='Enter')sendMsg()"/>
      <button id="sendBtn" onclick="sendMsg()" disabled>Send</button>
    </div>
  </main>
</div>

<script>
let SID = null;

/* ── customer changed ── */
function onCustomerChange() {
  const email = document.getElementById('sel').value;
  if (email) loadOrders(email);
  else document.getElementById('orderList').innerHTML = '<p class="hint">Select a customer to see orders.</p>';
}

async function loadOrders(email) {
  const r = await fetch('/api/orders?email=' + encodeURIComponent(email));
  const d = await r.json();
  const el = document.getElementById('orderList');
  if (!d.orders.length) { el.innerHTML = '<p class="hint">No orders found.</p>'; return; }
  el.innerHTML = d.orders.map(o => `
    <div class="ocard">
      <div class="oid">${o.order_id}</div>
      <div>${o.items}</div>
      <span class="badge s-${o.status}">${o.status}</span>
      <div class="amt">₹${o.amount_paid}</div>
    </div>`).join('');
}

/* ── start chat ── */
async function startChat() {
  const email = document.getElementById('sel').value;
  if (!email) { alert('Please choose a customer first.'); return; }

  const r = await fetch('/api/start', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({email})
  });
  const d = await r.json();
  SID = d.session_id;

  document.getElementById('chatWin').innerHTML = '';
  document.getElementById('toolBar').style.display = 'none';
  document.getElementById('approvalBox').style.display = 'none';
  document.getElementById('msgIn').disabled = false;
  document.getElementById('msgIn').placeholder = 'Type your message…';
  document.getElementById('sendBtn').disabled = false;
  document.getElementById('newBtn').style.display = 'block';
  document.getElementById('msgIn').focus();

  addMsg('bot', "Hi! I'm the Basket Lane support assistant. How can I help you today?");
}

/* ── reset ── */
function resetChat() {
  SID = null;
  document.getElementById('chatWin').innerHTML = `
    <div id="empty">
      <div class="eicon">💬</div>
      <p>Choose a customer and click <strong>Start chat</strong>.</p>
    </div>`;
  document.getElementById('toolBar').style.display = 'none';
  document.getElementById('approvalBox').style.display = 'none';
  document.getElementById('msgIn').disabled = true;
  document.getElementById('msgIn').placeholder = 'Choose a customer first…';
  document.getElementById('sendBtn').disabled = true;
  document.getElementById('newBtn').style.display = 'none';
  document.getElementById('sel').value = '';
  document.getElementById('orderList').innerHTML = '<p class="hint">Select a customer to see orders.</p>';
}

/* ── send message ── */
async function sendMsg() {
  if (!SID) return;
  const inp = document.getElementById('msgIn');
  const text = inp.value.trim();
  if (!text) return;
  inp.value = '';
  inp.disabled = true;
  document.getElementById('sendBtn').disabled = true;

  addMsg('user', text);
  const typ = addTyping();

  const r = await fetch('/api/chat', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({session_id: SID, message: text})
  });
  const d = await r.json();
  typ.remove();

  if (d.error) {
    addMsg('sys', '⚠ ' + d.error);
    inp.disabled = false; document.getElementById('sendBtn').disabled = false;
  } else {
    addMsg('bot', d.reply);
    showTools(d.calls);
    if (d.pending_approval) {
      showApproval(d.pending_approval);
    } else {
      inp.disabled = false; document.getElementById('sendBtn').disabled = false; inp.focus();
    }
  }
}

/* ── approval ── */
function showApproval(info) {
  document.getElementById('approvalDetails').innerHTML =
    `<b>Order:</b> ${info.order_id}<br><b>Amount:</b> ₹${info.amount}<br><b>Reason:</b> ${info.reason}`;
  document.getElementById('approvalBox').style.display = 'block';
}

async function decide(yes) {
  document.getElementById('approvalBox').style.display = 'none';
  addMsg('sys', yes ? '✓ Refund approved by support team' : '✗ Refund rejected by support team');
  const typ = addTyping();

  const r = await fetch('/api/approve', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({session_id: SID, approved: yes})
  });
  const d = await r.json();
  typ.remove();

  if (d.error) addMsg('sys', '⚠ ' + d.error);
  else { addMsg('bot', d.reply); showTools(d.calls); }

  const inp = document.getElementById('msgIn');
  inp.disabled = false; document.getElementById('sendBtn').disabled = false; inp.focus();
}

/* ── helpers ── */
function addMsg(role, text) {
  const win = document.getElementById('chatWin');
  const d = document.createElement('div');
  const time = new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});
  if (role === 'sys') {
    d.className = 'msg sys';
    d.innerHTML = `<div class="bubble">${esc(text)}</div>`;
  } else {
    d.className = 'msg ' + role;
    const av = role === 'user' ? '👤' : '🤖';
    d.innerHTML = `<div class="avatar">${av}</div><div><div class="bubble">${esc(text)}</div><div class="ts">${time}</div></div>`;
  }
  win.appendChild(d);
  win.scrollTop = win.scrollHeight;
  return d;
}

function addTyping() {
  const win = document.getElementById('chatWin');
  const d = document.createElement('div');
  d.className = 'msg bot typing';
  d.innerHTML = `<div class="avatar">🤖</div><div class="bubble"><div class="tdot"></div><div class="tdot"></div><div class="tdot"></div></div>`;
  win.appendChild(d); win.scrollTop = win.scrollHeight;
  return d;
}

function showTools(calls) {
  if (!calls || !calls.length) return;
  const bar = document.getElementById('toolBar');
  bar.style.display = 'block';
  bar.innerHTML = calls.map(c => {
    const ok = !(c.result && c.result.error);
    return `<span class="tn">${esc(c.tool)}</span>(${esc(JSON.stringify(c.args))}) → <span class="${ok?'tok':'terr'}">${esc(JSON.stringify(c.result||{}).slice(0,110))}</span>`;
  }).join('\n');
}

function esc(s) {
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
</script>
</body>
</html>"""

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    orders = json.loads((DATA / "orders.json").read_text(encoding="utf-8"))
    seen = {}
    for o in orders:
        e = o["customer_email"]
        if e not in seen:
            seen[e] = o["customer_name"]
    customers = sorted([{"email": e, "name": n} for e, n in seen.items()], key=lambda x: x["name"])
    return render_template_string(HTML, customers=customers)


@app.route("/api/orders")
def api_orders():
    email = request.args.get("email", "").strip().lower()
    orders = json.loads((DATA / "orders.json").read_text(encoding="utf-8"))
    result = []
    for o in orders:
        if o["customer_email"].strip().lower() == email:
            items_str = ", ".join(f"{i['item']} ×{i['qty']}" for i in o["items"])
            result.append({"order_id": o["order_id"], "items": items_str,
                           "amount_paid": o["amount_paid"], "status": o["status"]})
    return jsonify({"orders": result})


@app.route("/api/start", methods=["POST"])
def api_start():
    data = request.get_json()
    email = data.get("email", "").strip().lower()
    sid = str(uuid.uuid4())
    tools = ToolBox.from_data(email)
    with _lock:
        _sessions[sid] = {
            "tools": tools,
            "conversation": [],
            "pending": None,
            "approval_answer": None,
            "event": threading.Event(),
        }
    return jsonify({"session_id": sid})


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json()
    sid = data.get("session_id")
    text = data.get("message", "").strip()

    with _lock:
        sess = _sessions.get(sid)
    if not sess:
        return jsonify({"error": "Session expired. Please start a new chat."})

    tools: ToolBox = sess["tools"]
    conv: list = sess["conversation"]
    tools.calls.clear()
    conv.append({"role": "user", "content": text})

    result_box: dict = {}
    err_box: dict = {}

    def approve(req: dict) -> bool:
        sess["pending"] = req
        sess["event"].clear()
        sess["event"].wait(timeout=300)
        ans = sess["approval_answer"]
        sess["pending"] = None
        sess["approval_answer"] = None
        return bool(ans)

    def run():
        try:
            result_box["reply"] = handle(conv, tools, approve).get("reply", "")
        except Exception as e:
            err_box["error"] = str(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()

    # Poll: return early if approval needed, else wait for completion
    for _ in range(1200):   # up to 120 s
        if not t.is_alive():
            break
        if sess["pending"]:
            return jsonify({
                "reply": "Let me check with our team before proceeding.",
                "pending_approval": sess["pending"],
                "calls": list(tools.calls),
            })
        time.sleep(0.1)

    t.join(timeout=5)

    if err_box:
        return jsonify({"error": err_box["error"]})

    reply = result_box.get("reply", "Sorry, something went wrong.")
    conv.append({"role": "assistant", "content": reply})
    return jsonify({"reply": reply, "pending_approval": None, "calls": list(tools.calls)})


@app.route("/api/approve", methods=["POST"])
def api_approve():
    data = request.get_json()
    sid = data.get("session_id")
    approved = bool(data.get("approved", False))

    with _lock:
        sess = _sessions.get(sid)
    if not sess:
        return jsonify({"error": "Session expired."})

    tools: ToolBox = sess["tools"]
    conv: list = sess["conversation"]

    sess["approval_answer"] = approved
    sess["event"].set()

    # Wait for handle() to append the assistant reply
    start_len = len(conv)
    for _ in range(300):   # up to 60 s
        if len(conv) > start_len:
            break
        time.sleep(0.2)

    reply = conv[-1]["content"] if conv and conv[-1]["role"] == "assistant" else (
        "Your refund has been processed." if approved else "The refund request was not approved."
    )
    return jsonify({"reply": reply, "calls": list(tools.calls)})


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    os.environ.setdefault("LLM_BASE_URL", "http://localhost:11434/v1")
    os.environ.setdefault("LLM_MODEL",    "llama3.1:8b")
    os.environ.setdefault("LLM_API_KEY",  "ollama")
    print("\n🛒  Basket Lane Support Agent  →  http://localhost:5000\n")
    app.run(debug=False, port=5000, threaded=True)
