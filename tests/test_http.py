import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from betablu.agent import Agent
from betablu.server import LocalServer

class HTTPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.server=LocalServer(("127.0.0.1",0),Agent(Path(cls.tmp.name)/"db.sqlite"))
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.port=cls.server.server_port
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join();cls.tmp.cleanup()
    def call(self,method,path,body=None,headers=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.port,timeout=4)
        h={"Content-Type":"application/json",**(headers or {})}
        conn.request(method,path,body=json.dumps(body) if body is not None else None,headers=h)
        response=conn.getresponse();payload=response.read();result=(response.status,payload,response.getheader("Content-Security-Policy"));conn.close();return result
    def test_home_and_assets(self):
        status,data,csp=self.call("GET","/")
        self.assertEqual(status,200);self.assertIn(b"BetaBlu",data);self.assertIn("frame-ancestors 'none'",csp)
        self.assertEqual(self.call("GET","/app.js")[0],200)
    def test_invalid_host(self):
        self.assertEqual(self.call("GET","/api/state",headers={"Host":"attacker.test"})[0],403)
    def test_cross_origin(self):
        self.assertEqual(self.call("GET","/api/session",headers={"Origin":"https://attacker.test"})[0],403)
    def test_missing_csrf(self):
        self.assertEqual(self.call("POST","/api/runs",{"request":"add task unauthorized"})[0],403)
    def test_http_workflow(self):
        token=json.loads(self.call("GET","/api/session")[1])["token"]
        h={"X-BetaBlu-CSRF":token}
        status,data,_=self.call("POST","/api/runs",{"request":"add task HTTP test"},h)
        self.assertEqual(status,201);run=json.loads(data);self.assertEqual(run["status"],"waiting")
        s=run["steps"][0]; status,data,_=self.call("POST","/api/decision",{"run_id":run["id"],"position":1,"token":s["approval"],"approve":True},h)
        self.assertEqual(status,200);self.assertEqual(json.loads(data)["status"],"finished")
        self.assertTrue(any(t["title"]=="HTTP test" for t in json.loads(self.call("GET","/api/state")[1])["tasks"]))
