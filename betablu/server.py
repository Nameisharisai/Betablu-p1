"""Loopback-only HTTP server for the single-user BetaBlu workspace."""
import argparse
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .agent import Agent

STATIC=Path(__file__).with_name("static")
ASSETS={"/":("index.html","text/html; charset=utf-8"),
        "/app.js":("app.js","application/javascript; charset=utf-8"),
        "/style.css":("style.css","text/css; charset=utf-8")}
class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self, address, agent):
        if address[0] != "127.0.0.1":
            raise ValueError("BetaBlu is loopback-only")
        super().__init__(address, Handler)
        self.agent=agent
        self.csrf=secrets.token_urlsafe(32)
    @property
    def origin(self):
        return f"http://127.0.0.1:{self.server_port}"

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # No user requests, API secrets, or bodies in the HTTP log.
        pass
    def send(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(content)
    def json(self,status,data):
        self.send(status,json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8")
    def allowed(self, write=False):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.json(403,{"error":"Invalid host"}); return False
        origin=self.headers.get("Origin")
        if origin and origin != self.server.origin:
            self.json(403,{"error":"Cross-origin requests are blocked"}); return False
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            self.json(403,{"error":"Cross-site requests are blocked"}); return False
        if write and not secrets.compare_digest(self.headers.get("X-BetaBlu-CSRF",""),self.server.csrf):
            self.json(403,{"error":"Missing or invalid workspace token"}); return False
        return True
    def do_GET(self):
        if not self.allowed(): return
        path=urlsplit(self.path).path
        if path in ASSETS:
            name,kind=ASSETS[path]; self.send(200,(STATIC/name).read_bytes(),kind); return
        try:
            if path=="/api/session": self.json(200,{"token":self.server.csrf,"mode":self.server.agent.mode})
            elif path=="/api/state": self.json(200,self.server.agent.snapshot())
            elif path.startswith("/api/runs/"): self.json(200,self.server.agent.get_run(path.rsplit("/",1)[1]))
            else: self.json(404,{"error":"Not found"})
        except ValueError as exc: self.json(400,{"error":str(exc)})
        except Exception: self.json(500,{"error":"Workspace error"})
    def do_POST(self):
        if not self.allowed(write=True): return
        try:
            if self.headers.get("Content-Type","").split(";")[0].strip()!="application/json":
                self.json(415,{"error":"JSON required"}); return
            length=int(self.headers.get("Content-Length","0"))
            if not 1<=length<=65536:
                self.json(413,{"error":"Request size out of range"}); return
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict): raise ValueError("JSON object required")
            path=urlsplit(self.path).path
            if path=="/api/runs" and set(data)=={"request"}:
                self.json(201,self.server.agent.start(data["request"]))
            elif path=="/api/decision" and set(data)=={"run_id","position","token","approve"}:
                self.json(200,self.server.agent.decide(data["run_id"],data["position"],data["token"],data["approve"]))
            else: self.json(400,{"error":"Invalid endpoint or arguments"})
        except (ValueError,TypeError,OverflowError) as exc: self.json(400,{"error":str(exc)})
        except Exception: self.json(500,{"error":"Workspace error; transaction rolled back"})

def main():
    import os
    parser=argparse.ArgumentParser(description="Run the local BetaBlu agent")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--db",default=os.getenv("BETABLU_DB","data/workspace.db"))
    args=parser.parse_args()
    server=LocalServer(("127.0.0.1",args.port),Agent(args.db))
    print(f"BetaBlu is ready at {server.origin}/",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__=="__main__": main()
