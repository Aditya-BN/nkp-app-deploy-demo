#!/usr/bin/env python3
"""Guestbook: a small web page that stores signatures in PostgreSQL."""
import html
import json
import os
import signal
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import pg8000.native

POD = socket.gethostname()
NODE = os.getenv("NODE_NAME", "unknown")
VERSION = os.getenv("APP_VERSION", "v1")
COLOR = os.getenv("APP_COLOR", "#7855FA")
DB = {
    "host": os.getenv("DB_HOST", "db"),
    # Not DB_PORT: Kubernetes injects DB_PORT=tcp://... for a Service named "db".
    "port": int(os.getenv("DATABASE_PORT", "5432")),
    "database": os.getenv("POSTGRES_DB", "guestbook"),
    "user": os.getenv("POSTGRES_USER", "guestbook"),
    "password": os.getenv("POSTGRES_PASSWORD", ""),
    "timeout": 2,
}


def query(sql, **params):
    conn = pg8000.native.Connection(**DB)
    try:
        return conn.run(sql, **params)
    finally:
        conn.close()


def state():
    """Return what this pod can see right now. A database outage is data, not a crash."""
    info = {"pod": POD, "node": NODE, "version": VERSION, "color": COLOR, "db_host": DB["host"]}
    try:
        rows = query("SELECT name, to_char(signed_at, 'HH24:MI:SS') FROM signatures ORDER BY id DESC LIMIT 15")
        info.update(db="connected", count=query("SELECT count(*) FROM signatures")[0][0],
                    signatures=[{"name": r[0], "at": r[1]} for r in rows])
    except Exception as exc:
        info.update(db="offline", error=type(exc).__name__, count=None, signatures=[])
    return info


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>NKP Guestbook</title>
<style>
body{margin:0;font-family:system-ui,Arial,sans-serif;background:#f5f3ff;color:#1c1530}
main{max-width:640px;margin:0 auto;padding:24px 16px}
h1{margin:0 0 4px;font-size:28px}.sub{color:#5b5470;margin:0 0 20px}
.card{background:#fff;border-radius:12px;padding:16px;margin-bottom:16px;box-shadow:0 1px 4px #0002}
.who{color:#fff;background:__COLOR__}.who b{font-size:18px;word-break:break-all}.who div{margin:3px 0}
#db{font-weight:700;padding:10px 12px;border-radius:8px;margin-bottom:16px}
.ok{background:#d9f7e6;color:#0b5c33}.bad{background:#fde0e0;color:#8f1313}
form{display:flex;gap:8px}input{flex:1;min-width:0;font-size:16px;padding:10px;border:1px solid #bbb;border-radius:8px}
button{font-size:16px;padding:10px 16px;border:0;border-radius:8px;background:#3d1f9e;color:#fff}
ul{list-style:none;margin:0;padding:0}li{display:flex;justify-content:space-between;gap:12px;padding:7px 0;border-bottom:1px solid #eee}
li span:last-child{color:#777;flex:none}
</style></head><body><main>
<h1>NKP Guestbook</h1><p class="sub">Sign it, then watch what survives.</p>
<div class="card who"><div>Served by pod <b id="pod"></b></div><div>Node: <span id="node"></span></div><div>App version: <span id="ver"></span></div></div>
<div id="db"></div>
<div class="card"><form method="post" action="sign"><input name="name" maxlength="40" placeholder="Your name" required autocomplete="off"><button>Sign</button></form></div>
<div class="card"><strong>Signatures: <span id="count">-</span></strong><ul id="list"></ul></div>
</main><script>
const t=(i,v)=>document.getElementById(i).textContent=v;
async function tick(){try{const s=await(await fetch('api',{cache:'no-store'})).json();
t('pod',s.pod);t('node',s.node);t('ver',s.version);const d=document.getElementById('db');
d.className=s.db==='connected'?'ok':'bad';d.textContent=s.db==='connected'?'Database connected ('+s.db_host+')':'Database offline, retrying...';
if(s.db==='connected'){t('count',s.count);const l=document.getElementById('list');l.replaceChildren(...s.signatures.map(x=>{
const li=document.createElement('li'),a=document.createElement('span'),b=document.createElement('span');a.textContent=x.name;b.textContent=x.at+' UTC';li.append(a,b);return li}))}
}catch(e){t('pod','(no response)')}}
tick();setInterval(tick,2000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="text/html; charset=utf-8", location=None):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if location:
            self.send_header("Location", location)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/healthz":
            self.send(200, "ok\n", "text/plain")
        elif path == "/api":
            self.send(200, json.dumps(state()) + "\n", "application/json")
        elif path == "/":
            self.send(200, PAGE.replace("__COLOR__", html.escape(COLOR, quote=True)))
        else:
            self.send(404, "not found\n", "text/plain")

    def do_POST(self):
        if self.path.split("?")[0] != "/sign":
            return self.send(404, "not found\n", "text/plain")
        length = min(int(self.headers.get("Content-Length") or 0), 1024)
        name = parse_qs(self.rfile.read(length).decode(errors="replace")).get("name", [""])[0].strip()[:40]
        if not name:
            return self.send(400, "name is required\n", "text/plain")
        try:
            query("INSERT INTO signatures (name, signed_by) VALUES (:name, :pod)", name=name, pod=POD)
        except Exception:
            return self.send(503, "database offline, try again\n", "text/plain")
        self.send(303, "", location="./")

    def log_message(self, fmt, *args):
        if not self.path.startswith("/healthz"):
            print(f"{self.address_string()} {fmt % args}", flush=True)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)
    server.daemon_threads = True
    # PID 1 ignores SIGTERM unless it installs a handler, so pods would otherwise take 30s to stop.
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=server.shutdown).start())
    print(f"guestbook {VERSION} listening on :8080 as {POD}", flush=True)
    server.serve_forever()
