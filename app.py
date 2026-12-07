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
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet"/>
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{
  --brand:#7c3aed;--brand-d:#6d28d9;--brand-light:#ede9fe;
  --accent:#06b6d4;--accent-d:#0891b2;
  --bg:#0f0f1a;--sidebar:#16162a;--surface:#1e1e35;
  --border:#2d2d4e;--text:#e2e8f0;--muted:#8b8bab;
  --user-bubble:#7c3aed;--bot-bubble:#1e1e35;
  --green:#10b981;--red:#ef4444;--yellow:#f59e0b;
}
body{font-family:'Inter',system-ui,sans-serif;background:var(--bg);color:var(--text);height:100vh;display:flex;flex-direction:column;overflow:hidden}

/* ── HEADER ── */
header{
  background:linear-gradient(135deg,#1a1a2e 0%,#16213e 50%,#0f3460 100%);
  color:#fff;padding:0 24px;height:60px;display:flex;align-items:center;gap:14px;
  border-bottom:1px solid var(--border);flex-shrink:0;position:relative;overflow:hidden;
}
header::after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,transparent,rgba(124,58,237,.08),transparent);pointer-events:none}
.logo-wrap{display:flex;align-items:center;gap:10px}
.logo-icon{width:34px;height:34px;background:linear-gradient(135deg,var(--brand),var(--accent));border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:1.1rem;box-shadow:0 0 16px rgba(124,58,237,.4)}
.logo-text{font-size:1.1rem;font-weight:700;letter-spacing:-.3px}
.logo-sub{font-size:.72rem;color:#94a3b8;margin-top:1px}
.header-right{margin-left:auto;display:flex;align-items:center;gap:10px}
.status-pill{display:flex;align-items:center;gap:6px;background:rgba(16,185,129,.12);border:1px solid rgba(16,185,129,.25);padding:4px 10px;border-radius:999px;font-size:.72rem;color:#34d399}
.status-dot{width:7px;height:7px;border-radius:50%;background:#10b981;animation:pulse 2s infinite}
@keyframes pulse{0%,100%{opacity:1;box-shadow:0 0 0 0 rgba(16,185,129,.4)}50%{opacity:.7;box-shadow:0 0 0 4px transparent}}

/* ── LAYOUT ── */
.layout{display:flex;flex:1;overflow:hidden}

/* ── SIDEBAR ── */
aside{
  width:300px;background:var(--sidebar);border-right:1px solid var(--border);
  display:flex;flex-direction:column;flex-shrink:0;
}
.sidebar-top{padding:16px 14px;border-bottom:1px solid var(--border)}
.sidebar-label{font-size:.68rem;font-weight:600;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin-bottom:8px}
#sel{
  width:100%;padding:9px 12px;background:var(--surface);border:1px solid var(--border);
  border-radius:10px;font-size:.85rem;color:var(--text);cursor:pointer;
  appearance:none;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%238b8bab' stroke-width='2'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");
  background-repeat:no-repeat;background-position:right 12px center;padding-right:32px;
}
#sel:focus{outline:none;border-color:var(--brand);box-shadow:0 0 0 3px rgba(124,58,237,.2)}
#sel option{background:#1e1e35}
.btn-start{
  width:100%;margin-top:10px;padding:10px;
  background:linear-gradient(135deg,var(--brand),var(--brand-d));
  color:#fff;border:none;border-radius:10px;font-size:.88rem;font-weight:600;
  cursor:pointer;letter-spacing:.02em;transition:opacity .15s,transform .1s;
  box-shadow:0 4px 14px rgba(124,58,237,.35);
}
.btn-start:hover{opacity:.9;transform:translateY(-1px)}
.btn-start:active{transform:translateY(0)}
.btn-new{
  width:100%;margin-top:6px;padding:8px;background:transparent;
  color:var(--muted);border:1px solid var(--border);border-radius:10px;
  font-size:.8rem;cursor:pointer;display:none;transition:all .15s;
}
.btn-new:hover{border-color:var(--brand);color:var(--brand)}

.sidebar-orders{flex:1;overflow-y:auto;padding:12px 14px;display:flex;flex-direction:column;gap:8px}
.orders-label{font-size:.68rem;font-weight:600;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin-bottom:4px}
.ocard{
  background:var(--surface);border:1px solid var(--border);border-radius:12px;
  padding:11px 13px;font-size:.8rem;cursor:default;transition:border-color .15s;
}
.ocard:hover{border-color:#4c4c7a}
.ocard-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:5px}
.oid{font-weight:700;color:var(--accent);font-size:.82rem}
.badge{padding:2px 8px;border-radius:999px;font-size:.67rem;font-weight:600}
.s-delivered{background:rgba(16,185,129,.15);color:#34d399;border:1px solid rgba(16,185,129,.2)}
.s-shipped{background:rgba(6,182,212,.15);color:#22d3ee;border:1px solid rgba(6,182,212,.2)}
.s-placed{background:rgba(245,158,11,.15);color:#fbbf24;border:1px solid rgba(245,158,11,.2)}
.s-cancelled{background:rgba(239,68,68,.15);color:#f87171;border:1px solid rgba(239,68,68,.2)}
.ocard-items{color:#94a3b8;margin-bottom:4px;font-size:.77rem}
.ocard-amt{color:var(--text);font-weight:600}
.hint{font-size:.78rem;color:var(--muted);text-align:center;padding:20px 0}

/* ── MAIN CHAT ── */
main{flex:1;display:flex;flex-direction:column;overflow:hidden;background:var(--bg)}

/* subtle grid bg */
#chatWin{
  flex:1;overflow-y:auto;padding:28px 28px;display:flex;flex-direction:column;gap:16px;
  background-image:radial-gradient(circle at 1px 1px,rgba(255,255,255,.03) 1px,transparent 0);
  background-size:28px 28px;
}
#chatWin::-webkit-scrollbar{width:4px}
#chatWin::-webkit-scrollbar-track{background:transparent}
#chatWin::-webkit-scrollbar-thumb{background:var(--border);border-radius:4px}

/* ── MESSAGES ── */
.msg{display:flex;gap:10px;max-width:72%;animation:fadeUp .2s ease}
@keyframes fadeUp{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.msg.user{align-self:flex-end;flex-direction:row-reverse}
.msg.bot{align-self:flex-start}
.avatar{
  width:34px;height:34px;border-radius:50%;display:flex;align-items:center;
  justify-content:center;font-size:1rem;flex-shrink:0;
}
.msg.user .avatar{background:linear-gradient(135deg,var(--brand),var(--accent));box-shadow:0 2px 8px rgba(124,58,237,.35)}
.msg.bot .avatar{background:var(--surface);border:1px solid var(--border)}
.bubble{
  padding:11px 15px;border-radius:18px;line-height:1.6;font-size:.875rem;
  white-space:pre-wrap;word-break:break-word;
}
.msg.user .bubble{
  background:linear-gradient(135deg,var(--brand),#6d28d9);color:#fff;
  border-bottom-right-radius:4px;box-shadow:0 4px 14px rgba(124,58,237,.25);
}
.msg.bot .bubble{
  background:var(--surface);color:var(--text);border-bottom-left-radius:4px;
  border:1px solid var(--border);box-shadow:0 2px 8px rgba(0,0,0,.2);
}
.ts{font-size:.67rem;color:var(--muted);margin-top:4px;align-self:flex-end}
.msg.sys{align-self:center}
.msg.sys .bubble{
  background:rgba(245,158,11,.1);color:#fbbf24;border:1px solid rgba(245,158,11,.2);
  border-radius:999px;font-size:.75rem;padding:4px 16px;
}

/* ── TYPING ── */
.typing .bubble{display:flex;gap:5px;align-items:center;padding:14px 16px}
.tdot{width:7px;height:7px;border-radius:50%;background:var(--muted);animation:bonce 1.3s infinite}
.tdot:nth-child(2){animation-delay:.2s}
.tdot:nth-child(3){animation-delay:.4s}
@keyframes bonce{0%,80%,100%{transform:translateY(0);opacity:.6}40%{transform:translateY(-7px);opacity:1}}

/* ── EMPTY STATE ── */
#empty{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;color:var(--muted)}
.empty-icon{
  width:72px;height:72px;background:linear-gradient(135deg,rgba(124,58,237,.2),rgba(6,182,212,.1));
  border:1px solid rgba(124,58,237,.2);border-radius:20px;display:flex;align-items:center;justify-content:center;font-size:2rem;
}
#empty p{font-size:.9rem;text-align:center;line-height:1.6;max-width:260px}

/* ── APPROVAL BOX ── */
#approvalBox{
  display:none;margin:0 20px 10px;
  background:linear-gradient(135deg,rgba(245,158,11,.08),rgba(239,68,68,.06));
  border:1px solid rgba(245,158,11,.25);border-radius:14px;padding:14px 16px;
}
#approvalBox h4{font-size:.85rem;font-weight:700;color:#fbbf24;margin-bottom:8px;display:flex;align-items:center;gap:6px}
#approvalDetails{font-size:.82rem;color:#cbd5e1;line-height:1.7;margin-bottom:12px}
#approvalDetails b{color:var(--text)}
.appBtns{display:flex;gap:8px}
.appBtns button{flex:1;padding:9px;border:none;border-radius:10px;font-size:.85rem;font-weight:600;cursor:pointer;transition:opacity .15s,transform .1s}
.appBtns button:hover{opacity:.88;transform:translateY(-1px)}
#appOk{background:linear-gradient(135deg,#10b981,#059669);color:#fff;box-shadow:0 3px 10px rgba(16,185,129,.3)}
#appNo{background:linear-gradient(135deg,#ef4444,#dc2626);color:#fff;box-shadow:0 3px 10px rgba(239,68,68,.3)}

/* ── TOOL LOG ── */
#toolBar{
  display:none;margin:0 20px 8px;background:#0a0a18;color:#6b7280;
  font-size:.7rem;font-family:'Cascadia Code',Consolas,monospace;
  padding:8px 12px;border-radius:10px;border:1px solid var(--border);
  white-space:pre;overflow-x:auto;max-height:80px;overflow-y:auto;
}
.tn{color:#a78bfa}.tok{color:#34d399}.terr{color:#f87171}

/* ── INPUT BAR ── */
#inputBar{
  padding:14px 20px;background:var(--sidebar);border-top:1px solid var(--border);
  display:flex;gap:10px;align-items:center;
}
#msgIn{
  flex:1;padding:11px 18px;background:var(--surface);border:1px solid var(--border);
  border-radius:999px;font-size:.88rem;color:var(--text);outline:none;
  transition:border-color .15s,box-shadow .15s;
}
#msgIn::placeholder{color:var(--muted)}
#msgIn:focus{border-color:var(--brand);box-shadow:0 0 0 3px rgba(124,58,237,.2)}
#sendBtn{
  width:42px;height:42px;background:linear-gradient(135deg,var(--brand),var(--brand-d));
  color:#fff;border:none;border-radius:50%;font-size:1.1rem;cursor:pointer;
  display:flex;align-items:center;justify-content:center;flex-shrink:0;
  box-shadow:0 4px 12px rgba(124,58,237,.35);transition:opacity .15s,transform .1s;
}
#sendBtn:hover{opacity:.9;transform:scale(1.05)}
#sendBtn:disabled,#msgIn:disabled{opacity:.35;cursor:not-allowed}
</style>
</head>
<body>

<header>
  <div class="logo-wrap">
    <div class="logo-icon">🛒</div>
    <div>
      <div class="logo-text">Basket Lane</div>
      <div class="logo-sub">Customer Support</div>
    </div>
  </div>
  <div class="header-right">
    <div class="status-pill"><div class="status-dot"></div> Agent Online</div>
  </div>
</header>

<div class="layout">
  <aside>
    <div class="sidebar-top">
      <div class="sidebar-label">Sign in as</div>
      <select id="sel" onchange="onCustomerChange()">
        <option value="">— choose customer —</option>
        {% for c in customers %}
        <option value="{{ c.email }}">{{ c.name }}</option>
        {% endfor %}
      </select>
      <button class="btn-start" onclick="startChat()">Start Chat →</button>
      <button class="btn-new" id="newBtn" onclick="resetChat()">↺ New Conversation</button>
    </div>
    <div class="sidebar-orders">
      <div class="orders-label">Your Orders</div>
      <div id="orderList"><p class="hint">Select a customer to see orders.</p></div>
    </div>
  </aside>

  <main>
    <div id="chatWin">
      <div id="empty">
        <div class="empty-icon">💬</div>
        <p>Choose a customer from the sidebar and click <strong>Start Chat</strong> to begin.</p>
      </div>
    </div>

    <div id="approvalBox">
      <h4>⚠️ Refund Approval Required</h4>
      <div id="approvalDetails"></div>
      <div class="appBtns">
        <button id="appOk" onclick="decide(true)">✓ Approve Refund</button>
        <button id="appNo" onclick="decide(false)">✗ Reject</button>
      </div>
    </div>

    <div id="toolBar"></div>

    <div id="inputBar">
      <input id="msgIn" type="text" placeholder="Choose a customer first…" disabled maxlength="500"
             onkeydown="if(event.key==='Enter')sendMsg()"/>
      <button id="sendBtn" onclick="sendMsg()" disabled title="Send">➤</button>
    </div>
  </main>
</div>

<script>
let SID = null;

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
      <div class="ocard-top">
        <span class="oid">${o.order_id}</span>
        <span class="badge s-${o.status}">${o.status}</span>
      </div>
      <div class="ocard-items">${o.items}</div>
      <div class="ocard-amt">₹${o.amount_paid.toLocaleString()}</div>
    </div>`).join('');
}

async function startChat() {
  const email = document.getElementById('sel').value;
  if (!email) { alert('Please choose a customer first.'); return; }
  const r = await fetch('/api/start', {
    method:'POST', headers:{'Content-Type':'application/json'},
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
  addMsg('bot', "Hi there! 👋 I'm the Basket Lane support assistant.\nHow can I help you today?");
}

function resetChat() {
  SID = null;
  document.getElementById('chatWin').innerHTML = `
    <div id="empty">
      <div class="empty-icon">💬</div>
      <p>Choose a customer from the sidebar and click <strong>Start Chat</strong> to begin.</p>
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
    method:'POST', headers:{'Content-Type':'application/json'},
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

function showApproval(info) {
  document.getElementById('approvalDetails').innerHTML =
    `<b>Order:</b> ${info.order_id} &nbsp;|&nbsp; <b>Amount:</b> ₹${info.amount} &nbsp;|&nbsp; <b>Reason:</b> ${info.reason}`;
  document.getElementById('approvalBox').style.display = 'block';
}

async function decide(yes) {
  document.getElementById('approvalBox').style.display = 'none';
  addMsg('sys', yes ? '✓ Refund approved by support team' : '✗ Refund request rejected');
  const typ = addTyping();
  const r = await fetch('/api/approve', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({session_id: SID, approved: yes})
  });
  const d = await r.json();
  typ.remove();
  if (d.error) addMsg('sys', '⚠ ' + d.error);
  else { addMsg('bot', d.reply); showTools(d.calls); }
  const inp = document.getElementById('msgIn');
  inp.disabled = false; document.getElementById('sendBtn').disabled = false; inp.focus();
}

function addMsg(role, text) {
  const win = document.getElementById('chatWin');
  const el = document.createElement('div');
  const time = new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});
  if (role === 'sys') {
    el.className = 'msg sys';
    el.innerHTML = `<div class="bubble">${esc(text)}</div>`;
  } else {
    el.className = 'msg ' + role;
    const av = role === 'user' ? '👤' : '🤖';
    el.innerHTML = `<div class="avatar">${av}</div><div><div class="bubble">${esc(text)}</div><div class="ts">${time}</div></div>`;
  }
  win.appendChild(el);
  win.scrollTop = win.scrollHeight;
  return el;
}

function addTyping() {
  const win = document.getElementById('chatWin');
  const el = document.createElement('div');
  el.className = 'msg bot typing';
  el.innerHTML = `<div class="avatar">🤖</div><div class="bubble"><div class="tdot"></div><div class="tdot"></div><div class="tdot"></div></div>`;
  win.appendChild(el); win.scrollTop = win.scrollHeight;
  return el;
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
