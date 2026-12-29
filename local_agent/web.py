"""Local web interface for Local Agent.

The server binds to loopback by default and uses only the Python standard
library. It intentionally exposes no remote-access mode.
"""
from __future__ import annotations

import json
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .agent import Agent

APP_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="color-scheme" content="dark">
  <title>Local Agent</title>
  <style>
    :root{
      color-scheme:dark;--bg:#141615;--rail:#191c1a;--panel:#202420;--panel2:#252b25;
      --line:#373f37;--text:#eef2e8;--muted:#adb9ad;--accent:#cbe989;--blue:#9bd6c3;--warn:#ffca8d
    }
    *{box-sizing:border-box}
    body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,sans-serif}
    button,textarea{font:inherit}
    button{cursor:pointer}
    button:disabled{opacity:.45;cursor:default}
    button:focus-visible,textarea:focus-visible,summary:focus-visible{outline:2px solid var(--blue);outline-offset:3px}
    .shell{height:100dvh;display:grid;grid-template-columns:264px minmax(0,1fr);overflow:hidden}
    aside{border-right:1px solid var(--line);background:var(--rail);padding:25px 19px;overflow:auto;display:flex;flex-direction:column;gap:16px}
    .brand,.status,.top-actions,.compose-box,.trace-head{display:flex;align-items:center;gap:10px}
    .brand{margin-bottom:4px}.mark{width:38px;height:38px;border-radius:12px;display:grid;place-items:center;background:var(--accent);color:#1d2817;font:700 15px ui-monospace,monospace}
    h1,h2,h3,p{margin:0}.brand h1{font-size:17px}.eyebrow,.meta,.trace-head,.card h2{font:650 11px/1.4 ui-monospace,monospace;letter-spacing:.11em;text-transform:uppercase}
    .eyebrow{color:var(--accent)}
    .status,.small,.hint{color:var(--muted);font-size:12px}.dot{width:7px;height:7px;border-radius:50%;background:var(--accent)}
    .card{border:1px solid var(--line);border-radius:12px;padding:12px;background:var(--panel)}
    .card h2{color:var(--muted);margin-bottom:7px}
    .facts,.side-list{display:grid;gap:5px}.fact{display:flex;justify-content:space-between;gap:8px;font-size:13px}
    .fact span:last-child{color:var(--muted);text-align:right;overflow-wrap:anywhere}.safe{color:var(--accent)!important}
    .side-list{color:var(--text);overflow-wrap:anywhere;font-size:13px}.side-list div{padding:5px 6px;background:var(--rail);border-radius:6px}
    .spacer{flex:1}.rail-note{border-top:1px solid var(--line);padding-top:12px}
    main{display:flex;flex-direction:column;min-width:0;min-height:0}
    .top{padding:17px clamp(18px,4vw,54px);display:flex;justify-content:space-between;gap:12px;align-items:center;border-bottom:1px solid var(--line);background:var(--rail)}
    .top h2{font-size:21px;line-height:1.2}
    .top-actions{justify-content:flex-end;flex-wrap:wrap}
    .badge,.ghost{border:1px solid var(--line);border-radius:8px;padding:7px 11px;font-size:12px}
    .badge{color:var(--accent);font:650 11px/1.5 ui-monospace,monospace}
    .ghost{background:var(--panel);color:var(--text)}
    .ghost:not(:disabled):hover,.suggestion:hover{border-color:var(--blue);background:var(--panel2)}
    .chat{flex:1;min-height:0;overflow:auto;padding:33px clamp(18px,6vw,86px);display:flex;flex-direction:column;gap:15px}
    .welcome{margin:auto 0;width:min(100%,700px);align-self:center}
    .welcome h3{font-size:clamp(31px,5vw,58px);line-height:1.01;letter-spacing:-.055em;margin:11px 0 15px;font-weight:660}
    .welcome p{font-size:16px;color:var(--muted);max-width:52ch;margin-bottom:24px}
    .suggestions{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px}
    .suggestion{display:grid;gap:7px;padding:12px;text-align:left;color:var(--text);font-size:13px;background:var(--panel);border:1px solid var(--line);border-radius:12px}
    .suggestion strong{font-size:11px;color:var(--accent);text-transform:uppercase;letter-spacing:.08em}
    .message{width:fit-content;max-width:min(100%,780px);overflow-wrap:anywhere;white-space:pre-wrap;padding:12px 17px;border-radius:14px;border:1px solid var(--line);background:var(--panel)}
    .user{align-self:flex-end;background:#303927}.meta{color:var(--muted);margin-bottom:5px}.activity{color:var(--muted)}
    .composer{padding:12px clamp(18px,6vw,86px) 18px;background:var(--bg)}
    .compose-box{border:1px solid var(--line);background:var(--panel);border-radius:14px;padding:9px;gap:8px;align-items:flex-end}
    .compose-box:focus-within{border-color:var(--blue)}
    textarea{flex:1;min-width:0;min-height:45px;max-height:145px;resize:vertical;color:var(--text);padding:11px 10px;background:transparent;border:0}
    .send{border:0;background:var(--accent);color:#18230f;font-weight:720;border-radius:9px;padding:11px 16px}
    .hint{margin-top:5px}.trace,.status-banner{margin:8px clamp(18px,6vw,86px);border:1px solid var(--line);border-radius:10px;background:var(--panel);padding:8px 14px}
    .trace{max-height:145px;overflow:auto}.trace-head{justify-content:space-between;color:var(--muted)}
    .trace-item{overflow-wrap:anywhere;font:12px/1.4 ui-monospace,monospace;padding-top:6px}.trace-item strong{color:var(--accent);margin-right:8px}
    .status-banner{color:var(--warn)}.mobile-details{display:none}
    @media(max-width:800px){
      .shell{height:auto;min-height:100dvh;grid-template-columns:1fr;overflow:visible}aside{display:none}
      main{min-height:100dvh}.top{align-items:flex-start;padding:14px 16px}.top h2{font-size:18px}
      .top-actions{gap:6px}.top-actions .badge{display:none}.ghost{padding:7px 8px}
      .mobile-details{display:block;margin:8px 16px;color:var(--muted);border-bottom:1px solid var(--line)}
      .mobile-details summary{cursor:pointer;padding:7px 0}.mobile-details div{overflow-wrap:anywhere;padding:0 0 10px}
      .chat{padding:21px 16px;overflow:visible;min-height:180px}.welcome h3{font-size:36px}
      .suggestions{grid-template-columns:1fr}.suggestion{grid-template-columns:75px 1fr;align-items:center}
      .composer{padding:10px 16px 14px;position:sticky;bottom:0}
      .status-banner,.trace{margin-left:16px;margin-right:16px}
    }
  </style>
</head>
<body>
<div class="shell">
  <aside>
    <div class="brand"><div class="mark" aria-hidden="true">&gt;_</div><div><div class="eyebrow">Local workbench</div><h1>Local Agent</h1></div></div>
    <div class="status"><span class="dot"></span><span id="statusText">Starting…</span></div>
    <section class="card"><h2>Runtime</h2><div class="facts">
      <div class="fact"><span>Backend</span><span id="backend">—</span></div>
      <div class="fact"><span>Model</span><span id="model">—</span></div>
      <div class="fact"><span>Execution</span><span id="execution" class="safe">—</span></div>
      <div class="fact"><span>Tools</span><span id="tools">—</span></div>
      <div class="fact"><span>Session</span><span id="messageCount">0 messages</span></div>
      <div class="fact"><span>Uptime</span><span id="uptime">0s</span></div>
    </div></section>
    <section class="card"><h2>Memory</h2><div id="memory" class="side-list"><div>No saved facts</div></div></section>
    <section class="card"><h2>Projects</h2><div id="projects" class="side-list"><div>No projects yet</div></div></section>
    <section class="card"><h2>Workspace</h2><div id="workspace" class="side-list"><div>No generated files</div></div></section>
    <div class="spacer"></div><div class="small rail-note">This interface runs on your computer. Some tools can make network requests.</div>
  </aside>
  <main>
    <header class="top"><div><div class="eyebrow">Local Agent</div><h2>Conversation</h2></div>
      <div class="top-actions"><span id="modeBadge" class="badge">Starting…</span><button id="exportChat" class="ghost" disabled>Save transcript</button><button id="clear" class="ghost">New session</button></div></header>
    <div id="connectionNotice" class="status-banner" role="status" hidden></div>
    <details class="mobile-details"><summary>Workbench details</summary><div id="mobileDetails"></div></details>
    <section id="chat" class="chat" role="log" aria-label="Conversation">
      <div id="welcome" class="welcome"><div class="eyebrow">Start here</div><h3>A workspace for your local agent.</h3>
        <p>Save a fact, start a project, or try a tool. In offline demo mode, you can explore the workbench without installing a model.</p>
        <div class="suggestions">
          <button class="suggestion" aria-label="Remember my preferred language is Python" data-prompt="Remember my preferred language is Python"><strong>Memory</strong>Remember my preferred language is Python</button>
          <button class="suggestion" aria-label="Create a project called portfolio_demo" data-prompt="Create a project called portfolio_demo"><strong>Projects</strong>Create a project called portfolio_demo</button>
          <button class="suggestion" aria-label="Run code that prints 42" data-prompt="Run code that prints 42"><strong>Tool demo</strong>Run code that prints 42</button>
        </div>
      </div>
    </section>
    <section id="trace" class="trace" hidden><div class="trace-head"><span>Tool activity</span><span id="traceCount"></span></div>
      <div id="traceItems"></div></section>
    <footer class="composer"><div class="compose-box"><textarea id="input" aria-label="Message Local Agent" rows="1" placeholder="Message Local Agent…"></textarea>
      <button id="send" class="send">Send</button></div><p class="hint">Enter to send · Shift+Enter for a new line</p></footer>
  </main>
</div>
<script>
const chat=document.querySelector('#chat'),input=document.querySelector('#input'),send=document.querySelector('#send');
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
function message(role,text){document.querySelector('#welcome')?.remove();const el=document.createElement('div');
  el.className='message '+role;el.innerHTML=`<div class="meta">${role==='user'?'You':'Local Agent'}</div>${esc(text)}`;
  chat.appendChild(el);chat.scrollTop=chat.scrollHeight;exportChat.disabled=false}
const welcome=chat.firstElementChild.cloneNode(true),clear=document.querySelector('#clear'),exportChat=document.querySelector('#exportChat');
const notice=document.querySelector('#connectionNotice');
function setNotice(text){notice.textContent=text;notice.hidden=!text}
function duration(s){if(s<60)return s+'s';const m=Math.floor(s/60);return m<60?m+'m':Math.floor(m/60)+'h '+m%60+'m'}
function bytes(n){return n<1024?n+' B':(n/1024).toFixed(1)+' KB'}
async function refresh(){const s=await request('/api/status');
  document.querySelector('#modeBadge').textContent=s.backend==='mock'?'Offline demo':'Local model';
  document.querySelector('#mobileDetails').textContent=
    (s.backend==='mock'?'Offline demo':s.backend+' · '+s.model)+' · Execution '+(s.execution?'enabled':'off')+
    ' · '+s.memory.length+' saved facts · '+s.projects.length+' projects · '+s.workspace.length+' files';
  document.querySelector('#statusText').textContent=s.ready?'Ready':'Unavailable';document.querySelector('#backend').textContent=s.backend;
  document.querySelector('#model').textContent=s.backend==='mock'?'No model required':s.model;document.querySelector('#execution').textContent=s.execution?'Enabled':'Safely disabled';
  document.querySelector('#tools').textContent=s.tools;document.querySelector('#messageCount').textContent=s.messages+' messages';
  document.querySelector('#uptime').textContent=duration(s.uptime_seconds);
  const mem=document.querySelector('#memory');mem.innerHTML=s.memory.length?s.memory.map(([k,v])=>`<div>${esc(k)}: ${esc(typeof v==='string'?v:JSON.stringify(v))}</div>`).join(''):'<div>No saved facts</div>';
  const projects=document.querySelector('#projects');projects.innerHTML=s.projects.length?s.projects.map(p=>`<div>${esc(p)}</div>`).join(''):'<div>No projects yet</div>';
  const workspace=document.querySelector('#workspace');workspace.innerHTML=s.workspace.length?s.workspace.map(f=>`<div>${esc(f.path)} <span class="small">${bytes(f.size)}</span></div>`).join(''):'<div>No generated files</div>'}
function showTrace(items){const trace=document.querySelector('#trace'),box=document.querySelector('#traceItems');
  if(!items?.length){trace.hidden=true;return}trace.hidden=false;document.querySelector('#traceCount').textContent=items.length+' events';
  box.innerHTML=items.map(i=>`<div class="trace-item"><strong>${esc(i.kind)}</strong><span>${esc(i.name)} · ${esc(JSON.stringify(i.detail))}</span></div>`).join('')}
async function submit(text=input.value.trim()){if(!text||send.disabled)return;input.value='';message('user',text);send.disabled=clear.disabled=true;
  const act=document.createElement('div');act.className='activity';act.textContent='Thinking locally…';chat.appendChild(act);
  try{const data=await request('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
    act.remove();message('assistant',data.reply);showTrace(data.activity);void updateStatus()}
  catch(e){act.remove();if(!input.value)input.value=text;message('assistant','I could not complete that request: '+e.message)}
  finally{send.disabled=clear.disabled=false;input.focus()}}
async function request(path,options){
  const r=await fetch(path,options),data=await r.json();
  if(!r.ok)throw new Error(data.error||'Request failed');return data}
async function updateStatus(){
  try{await refresh();setNotice('')}
  catch{setNotice('Cannot reach the local workbench. Check that the server is running.')}}
send.addEventListener('click',()=>submit());input.addEventListener('keydown',e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();submit()}});
chat.addEventListener('click',e=>{const b=e.target.closest('.suggestion');if(b)submit(b.dataset.prompt)});
clear.addEventListener('click',async()=>{
  if(clear.disabled)return;
  send.disabled=clear.disabled=true;
  try{await request('/api/session/clear',{method:'POST'});chat.replaceChildren(welcome.cloneNode(true));exportChat.disabled=true;showTrace([]);await updateStatus()}
  catch{setNotice('Could not start a new session. Your conversation was left on screen.')}
  finally{send.disabled=clear.disabled=false;input.focus()}});
exportChat.addEventListener('click',async()=>{
  exportChat.disabled=true;
  try{
    const {history}=await request('/api/session');
    if(!history.length){setNotice('There is no conversation to save yet.');return}
    const text=history.map(m=>(m.role==='user'?'You':'Local Agent')+': '+m.text).join('\n\n');
    const url=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));
    const link=document.createElement('a');link.href=url;link.download='local-agent-transcript.txt';
    link.click();setTimeout(()=>URL.revokeObjectURL(url),5000)
  }catch{setNotice('Could not save the transcript. Your session is still open.')}
  finally{exportChat.disabled=!chat.querySelector('.message')}
});
async function start(){
  send.disabled=clear.disabled=true;
  try{const {history}=await request('/api/session');history.forEach(m=>message(m.role,m.text))}
  catch{setNotice('Could not load the current conversation.')}
  finally{send.disabled=clear.disabled=false;input.focus()}}
void start();void updateStatus();setInterval(updateStatus,10000);
</script>
</body></html>"""


class LocalAgentHandler(BaseHTTPRequestHandler):
    agent: Agent
    agent_lock: threading.Lock
    started_at: float
    session_history: list[dict[str, str]]

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _workspace_files(self) -> list[dict[str, Any]]:
        files = []
        for path in sorted(self.agent.cfg.workspace_dir.rglob("*")):
            if path.is_file():
                files.append({
                    "path": str(path.relative_to(self.agent.cfg.workspace_dir)),
                    "size": path.stat().st_size,
                })
        return files[:100]

    def do_GET(self) -> None:
        if self.path == "/":
            body = APP_HTML.encode()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/api/status":
            with self.agent_lock:
                payload = {
                    "ready": True,
                    "backend": self.agent.cfg.llm_backend,
                    "model": self.agent.cfg.model,
                    "execution": self.agent.cfg.allow_execution,
                    "memory": list(self.agent.memory.all_kv().items()),
                    "projects": self.agent.projects.list_projects(),
                    "workspace": self._workspace_files(),
                    "tools": len(self.agent.registry.names()),
                    "messages": len(self.session_history),
                    "uptime_seconds": int(time.time() - self.started_at),
                }
            self._json(payload)
            return
        if self.path == "/api/session":
            with self.agent_lock:
                history = list(self.session_history)
            self._json({"history": history})
            return
        self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path == "/api/session/clear":
            with self.agent_lock:
                self.agent.messages = [{"role": "system", "content": self.agent._system_context()}]
                self.session_history.clear()
            self._json({"cleared": True})
            return
        if self.path != "/api/chat":
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 100_000)
            payload = json.loads(self.rfile.read(length))
            message = str(payload.get("message", "")).strip()
            if not message:
                raise ValueError("Message is required")
            activity: list[dict[str, Any]] = []

            def on_activity(kind: str, detail: Any) -> None:
                if kind == "tool" and detail:
                    name, args = detail
                    activity.append({"kind": "tool", "name": name, "detail": args})
                elif kind == "result" and detail:
                    name, result = detail
                    activity.append({"kind": "result", "name": name, "detail": str(result)[:240]})

            with self.agent_lock:
                reply = self.agent.ask(message, on_activity=on_activity)
                self.session_history.extend([
                    {"role": "user", "text": message},
                    {"role": "assistant", "text": reply},
                ])
            self._json({"reply": reply, "activity": activity})
        except (ValueError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            self._json({"error": f"Agent error: {exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)


def run_web(agent: Agent, host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    """Run the local-only web interface until interrupted."""
    handler = type(
        "ConfiguredHandler",
        (LocalAgentHandler,),
        {
            "agent": agent,
            "agent_lock": threading.Lock(),
            "started_at": time.time(),
            "session_history": [],
        },
    )
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    url = f"http://{host}:{port}"
    print(f"Local Agent web app: {url}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
