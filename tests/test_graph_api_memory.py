import json
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from betablu.agent import Agent
from betablu.api import create_app
from betablu.graph import make_graph
from betablu.memory import Supermemory

class FakeMemory:
    namespace="test_account"
    base="https://api.supermemory.ai"
    def __init__(self,fail=False):self.calls=[];self.fail=fail
    def execute(self,name,args,operation_id):
        self.calls.append((name,args,operation_id))
        if self.fail: raise RuntimeError("timeout")
        return {"accepted":True,"indexed":False} if name=="supermemory_store" else {"results":[{"memory":"test fact"}]}

class IntegrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"workspace.db"
        self.memory=FakeMemory();self.agent=Agent(self.path,memory=self.memory)
        self.client=TestClient(create_app(self.agent),base_url="http://127.0.0.1:8765")
        self.token=self.client.get("/api/session").json()["token"]
        self.h={"X-BetaBlu-CSRF":self.token}
    def tearDown(self):self.client.close();self.tmp.cleanup()
    def start(self,request):return self.client.post("/api/runs",json={"request":request},headers=self.h)
    def decide(self,run,approve=True):
        s=next(s for s in run["steps"] if s["status"]=="waiting")
        return self.client.post("/api/decision",json={"run_id":run["id"],"position":s["position"],"token":s["approval"],"approve":approve},headers=self.h)
    def test_real_langgraph_nodes(self):
        with self.agent.connect() as db:
            nodes=make_graph(self.agent,db).get_graph().nodes
        self.assertTrue({"review_decision","select_next","execute_read","approval_gate"} <= set(nodes))
    def test_fastapi_multi_step(self):
        r=self.start("add task Graph demo\nremember Graph memory\nlist tasks")
        self.assertEqual(r.status_code,201);run=r.json();self.assertEqual(run["status"],"waiting")
        run=self.decide(run).json();run=self.decide(run).json()
        self.assertEqual([s["status"] for s in run["steps"]],["done","done","done"])
        self.assertEqual(self.client.get("/api/state").json()["engine"],"langgraph")
        self.assertEqual(self.client.get("/api/state").json()["notes"][0]["text"],"Graph memory")
    def test_fastapi_body_schema(self):
        self.assertEqual(self.client.post("/api/runs",json={"request":"list tasks","admin":True},headers=self.h).status_code,422)
    def test_fastapi_csrf(self):
        self.assertEqual(self.client.post("/api/runs",json={"request":"list tasks"}).status_code,403)
    def test_fastapi_host_and_origin(self):
        self.assertEqual(self.client.get("/api/state",headers={"Host":"fake.test"}).status_code,403)
        self.assertEqual(self.client.get("/api/state",headers={"Origin":"https://fake.test"}).status_code,403)
    def test_openapi_schema(self):self.assertEqual(self.client.get("/api/openapi.json").status_code,200)
    def test_remote_store_requires_approval(self):
        r=self.start("supermemory store test preference").json()
        self.assertEqual(r["steps"][0]["status"],"waiting")
        self.assertEqual(r["steps"][0]["args"]["text"],"test preference")
        self.assertEqual(r["steps"][0]["result"]["destination"]["namespace"],"test_account")
        self.assertEqual(self.memory.calls,[])
        out=self.decide(r).json()
        self.assertEqual(out["steps"][0]["status"],"done");self.assertFalse(out["steps"][0]["result"]["indexed"])
        self.assertEqual(len(self.memory.calls),1)
        self.assertEqual(self.decide(r).status_code,400)
        self.assertEqual(len(self.memory.calls),1)
    def test_remote_search_can_be_denied(self):
        r=self.start("supermemory search test query").json();self.decide(r,False)
        self.assertEqual(self.memory.calls,[])
    def test_remote_failure_stays_failed_no_retry(self):
        self.memory.fail=True
        r=self.start("supermemory store example").json();s=self.decide(r).json()
        self.assertEqual(s["steps"][0]["status"],"failed")
        self.agent.dispatch_memory(r["id"])
        self.assertEqual(len(self.memory.calls),1)
    def test_remote_search_result(self):
        r=self.start("supermemory search test query").json();s=self.decide(r).json()
        self.assertEqual(s["steps"][0]["result"]["results"][0]["memory"],"test fact")
    def test_reconfigured_namespace_blocks_transfer(self):
        r=self.start("supermemory store sensitive").json()
        self.memory.namespace="changed"
        out=self.decide(r).json();self.assertEqual(out["steps"][0]["status"],"failed")
        self.assertEqual(self.memory.calls,[])
    def test_v5_adapter_http_contract(self):
        observed=[]
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def read(self,size): return b'{"status":"queued","id":"doc"}'
        class Opener:
            def open(self,req,timeout):
                observed.append((req.full_url,json.loads(req.data),req.get_header("Authorization"))); return Response()
        m=Supermemory("test","test_account",opener=Opener())
        result=m.execute("supermemory_store",{"text":"mock"}, "op-1")
        self.assertEqual(observed[0][0],"https://api.supermemory.ai/ns/test_account/document")
        self.assertEqual(observed[0][1]["id"],"op-1")
        self.assertFalse(result["indexed"])
