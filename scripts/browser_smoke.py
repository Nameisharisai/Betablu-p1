"""Real Chromium end-to-end smoke test for BetaBlu's FastAPI/LangGraph UI.
Run: pip install playwright; playwright install chromium; python scripts/browser_smoke.py
Optional BETABLU_CHROMIUM path to a locally installed compatible binary.
"""
import os
import sys
import socket
import tempfile
import threading
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright, expect
expect.set_options(timeout=30000)
import uvicorn
from betablu.agent import Agent
from betablu.api import create_app

def main():
    with tempfile.TemporaryDirectory() as d:
        sock=socket.socket()
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
        app=create_app(Agent(Path(d)/"browser-test.db"),port)
        config=uvicorn.Config(app,host="127.0.0.1",port=port,access_log=False,log_level="warning")
        server=uvicorn.Server(config)
        thread=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True);thread.start()
        for _ in range(100):
            if server.started: break
            time.sleep(0.05)
        else: raise RuntimeError("FastAPI server did not start")
        try:
            with sync_playwright() as p:
                executable=os.getenv("BETABLU_CHROMIUM")
                args={"headless":True}
                if executable:args["executable_path"]=executable
                browser=p.chromium.launch(**args)
                page=browser.new_page(viewport={"width":1366,"height":900})
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{port}/",wait_until="domcontentloaded")
                expect(page.locator("#mode")).to_have_text("Local fallback")
                page.get_by_role("button",name="Plan interview",exact=True).click()
                page.get_by_role("button",name="Plan & run",exact=True).click()
                expect(page.get_by_role("button",name="Approve once")).to_be_visible()
                page.get_by_role("button",name="Approve once").click()
                expect(page.locator("#tasks")).to_contain_text("Prepare for my Google interview")
                page.get_by_role("button",name="Approve once").click()
                expect(page.locator("#run")).to_contain_text("Finished")
                expect(page.locator("#notes")).to_contain_text("I prefer English practice")
                page.reload()
                expect(page.locator("#notes")).to_contain_text("I prefer English practice")
                page.locator("#request").fill("add task Do not save this")
                page.get_by_role("button",name="Plan & run",exact=True).click()
                page.get_by_role("button",name="Deny",exact=True).click()
                expect(page.locator("#run")).to_contain_text("denied")
                expect(page.locator("#tasks")).not_to_contain_text("Do not save this")
                page.locator("#request").fill("calculate (8*12)+25")
                page.get_by_role("button",name="Plan & run",exact=True).click()
                expect(page.locator("#run")).to_contain_text("121")
                # Every basic tool via the interactive chat surface.
                def request(text,approve=False):
                    expect(page.locator("#request")).to_be_enabled()
                    page.locator("#request").fill(text)
                    page.get_by_role("button",name="Plan & run",exact=True).click()
                    # Do not mistake a previous run's Finished badge for the new run.
                    expect(page.locator("#run .user-message")).to_have_text(text)
                    if approve: page.get_by_role("button",name="Approve once").click()
                    expect(page.locator("#run")).to_contain_text("Finished")
                    expect(page.locator("#request")).to_be_enabled()
                request("save document Interview checklist | Prepare answers and examples",True)
                expect(page.locator("#documents")).to_contain_text("Interview checklist")
                request("read document Interview checklist")
                expect(page.locator("#run")).to_contain_text("Prepare answers and examples")
                request("draft email Recruiter follow-up | Hello, thank you for your time.",True)
                expect(page.locator("#documents")).to_contain_text("Recruiter follow-up")
                expect(page.locator("#run")).to_contain_text("not sent")
                request("remind 2020-01-01T09:00:00+05:30 | Review applications",True)
                expect(page.locator("#reminders")).to_contain_text("Due now")
                request("ack reminder 1",True)
                expect(page.locator("#reminders")).to_contain_text("Acknowledged")
                request("recall English")
                expect(page.locator("#run")).to_contain_text("I prefer English practice")
                request("complete task 1",True)
                expect(page.locator("#tasks .complete")).to_contain_text("Prepare for my Google interview")
                page.get_by_role("button",name="Open plugins and tools").click()
                expect(page.get_by_role("button",name="GitHub · not connected")).to_be_disabled()
                page.get_by_role("button",name="Memory · available").click()
                expect(page.locator("#request")).to_have_value("recall")
                page.get_by_role("button",name="Plan & run",exact=True).click()
                expect(page.locator("#run")).to_contain_text("I prefer English practice")
                page.get_by_text("Reminders",exact=True).click()
                page.get_by_text("Documents & drafts",exact=True).click()
                page.screenshot(path=os.getenv("BETABLU_SCREENSHOT","/tmp/BetaBlu-working-desktop.png"),full_page=True)
                page.set_viewport_size({"width":390,"height":844})
                page.get_by_role("button",name="Show taskbar").click()
                expect(page.get_by_role("button",name="New conversation")).to_be_visible()
                page.keyboard.press("Escape")
                page.get_by_role("button",name="Toggle activity panel").click()
                expect(page.get_by_text("No computer session",exact=True)).to_be_visible()
                page.get_by_role("button",name="Close activity panel").click()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),"Mobile horizontal overflow"
                page.screenshot(path=os.getenv("BETABLU_MOBILE_SCREENSHOT","/tmp/BetaBlu-working-mobile.png"),full_page=True)
                assert not errors,errors
                browser.close()
                print("PASS: real browser + FastAPI/LangGraph; approval/denial, SQL persistence, calculator, document write/read, email draft, reminder due/ack, memory recall, task completion, plugins menu, mobile navigation, no JS errors.")
        finally:
            server.should_exit=True;thread.join(timeout=5)
if __name__=="__main__":main()
