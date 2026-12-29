"""Real browser test for the reasoning-mode transport, using a scripted local model endpoint (not a real model)."""
import json
import os
import socket
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright, expect
expect.set_options(timeout=30000)
import uvicorn
from betablu.api import create_app
from betablu.brain import BrainAgent, ChatBrain

seen=[]
class FakeProvider(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        req=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        messages=req["messages"];last=messages[-1];seen.append(last)
        def tool(name,args,ident):
            return {"finish_reason":"tool_calls","message":{"tool_calls":[{"id":ident,"type":"function","function":{"name":name,"arguments":json.dumps(args)}}]}}
        if last["role"]=="user":
            choice=tool("calculate",{"expression":"6*7"},"calc-1")
        elif last["role"]=="tool" and last["tool_call_id"]=="calc-1":
            result=json.loads(last["content"]);assert result["result"]["answer"]==42
            choice=tool("add_task",{"title":"Review the result 42"},"save-2")
        elif last["role"]=="tool" and last["tool_call_id"]=="save-2":
            result=json.loads(last["content"]);assert result["status"]=="done" and result["result"]["task_id"]==1
            choice={"finish_reason":"stop","message":{"content":"Six times seven is 42. I created your task after you approved it."}}
        else:raise AssertionError(last)
        body=json.dumps({"choices":[choice]}).encode();self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
def main():
    provider=ThreadingHTTPServer(("127.0.0.1",0),FakeProvider)
    pt=threading.Thread(target=provider.serve_forever,daemon=True);pt.start()
    with tempfile.TemporaryDirectory() as d:
        sock=socket.socket();sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        agent=BrainAgent(Path(d)/"workspace.db",ChatBrain(f"http://127.0.0.1:{provider.server_port}/v1/chat/completions","test-only"))
        server=uvicorn.Server(uvicorn.Config(create_app(agent,port),host="127.0.0.1",port=port,access_log=False,log_level="warning"))
        st=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True);st.start()
        for _ in range(100):
            if server.started:break
            time.sleep(.05)
        try:
            with sync_playwright() as p:
                args={"headless":True};exe=os.getenv("BETABLU_CHROMIUM")
                if exe:args["executable_path"]=exe
                browser=p.chromium.launch(**args);page=browser.new_page(viewport={"width":1366,"height":900});errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{port}/",wait_until="domcontentloaded")
                expect(page.locator("#mode")).to_have_text("AI reasoning")
                page.locator("#request").fill("Can you work out six times seven and make me a task to review the answer?")
                page.get_by_role("button",name="Plan & run",exact=True).click()
                expect(page.locator("#run")).to_contain_text("Answer: 42")
                expect(page.get_by_role("button",name="Approve once")).to_be_visible()
                assert not agent.snapshot()["tasks"]
                page.get_by_role("button",name="Approve once").click()
                expect(page.locator("#run")).to_contain_text("Six times seven is 42. I created your task after you approved it.")
                expect(page.locator("#tasks")).to_contain_text("Review the result 42")
                assert len(seen)==3 and not errors
                page.screenshot(path=os.getenv("BETABLU_BRAIN_SCREENSHOT","/tmp/BetaBlu-brain-mock.png"),full_page=True)
                browser.close()
                print("PASS: natural-language UI → actual local HTTP model protocol (scripted provider) → calculator → approval → durable task creation → model final response.")
        finally:
            server.should_exit=True;st.join(timeout=5);provider.shutdown();provider.server_close();pt.join()
if __name__=="__main__":main()
