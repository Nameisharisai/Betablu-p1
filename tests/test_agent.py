import concurrent.futures
import json
import tempfile
import unittest
from pathlib import Path
from betablu.agent import Agent, calculate, offline_plan, validate_plan, step, provider_plan

class AgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"agent.db"
        self.agent=Agent(self.path)
    def tearDown(self): self.tmp.cleanup()
    def decision(self, run, approve=True):
        s=next(s for s in run["steps"] if s["status"]=="waiting")
        return self.agent.decide(run["id"],s["position"],s["approval"],approve)
    def test_remember_requires_approval_and_persists(self):
        r=self.agent.start("remember Prefer English")
        self.assertEqual(r["status"],"waiting")
        self.assertEqual(self.agent.snapshot()["notes"],[])
        result=self.decision(r)
        self.assertEqual(result["status"],"finished")
        reopened=Agent(self.path)
        self.assertEqual(reopened.start("recall english")["steps"][0]["result"][0]["text"],"Prefer English")
    def test_deny_no_write(self):
        r=self.decision(self.agent.start("add task Interview"),False)
        self.assertEqual(r["steps"][0]["status"],"denied")
        self.assertEqual(self.agent.snapshot()["tasks"],[])
    def test_replay_rejected(self):
        r=self.agent.start("add task Interview")
        self.decision(r)
        with self.assertRaises(ValueError): self.decision(r)
        self.assertEqual(len(self.agent.snapshot()["tasks"]),1)
    def test_wrong_token(self):
        r=self.agent.start("add task One")
        with self.assertRaises(ValueError): self.agent.decide(r["id"],1,"wrong",True)
        self.assertEqual(self.agent.snapshot()["tasks"],[])
    def test_cross_run_token(self):
        r=self.agent.start("add task One"); s=self.agent.start("add task Two")
        with self.assertRaises(ValueError): self.agent.decide(s["id"],1,r["steps"][0]["approval"],True)
        self.assertEqual(self.agent.snapshot()["tasks"],[])
    def test_concurrent_approval_only_once(self):
        r=self.agent.start("add task Concurrent")
        def execute():
            try: self.decision(r);return True
            except ValueError:return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
            results=list(e.map(lambda _:execute(),range(2)))
        self.assertEqual(results.count(True),1)
        self.assertEqual(len(self.agent.snapshot()["tasks"]),1)
    def test_sequential_steps_not_executed_early(self):
        r=self.agent.start("add task First\nremember Second\nlist tasks")
        self.assertEqual([s["status"] for s in r["steps"]],["waiting","queued","queued"])
        r=self.decision(r)
        self.assertEqual([s["status"] for s in r["steps"]],["done","waiting","queued"])
        r=self.decision(r)
        self.assertEqual([s["status"] for s in r["steps"]],["done","done","done"])
        self.assertEqual(r["steps"][2]["result"][0]["title"],"First")
    def test_pending_restored(self):
        r=self.agent.start("remember restart")
        self.agent=Agent(self.path)
        self.decision(self.agent.get_run(r["id"]))
        self.assertEqual(self.agent.snapshot()["notes"][0]["text"],"restart")
    def test_task_completion(self):
        self.decision(self.agent.start("add task Apply"))
        r=self.decision(self.agent.start("complete task 1"))
        self.assertEqual(r["steps"][0]["status"],"done")
        self.assertEqual(self.agent.snapshot()["tasks"][0]["done"],1)
    def test_missing_task_fails(self):
        r=self.decision(self.agent.start("complete task 9"))
        self.assertEqual(r["steps"][0]["status"],"failed")
    def test_document_and_email_draft_not_sent(self):
        r=self.decision(self.agent.start("draft email Hello | Hi recruiter"))
        self.assertFalse(r["steps"][0]["result"]["sent"])
        read=self.agent.start("read document Hello")["steps"][0]["result"]
        self.assertEqual(read["kind"],"email_draft")
        self.assertEqual(read["body"],"Hi recruiter")
    def test_document_duplicate_preserves_original(self):
        self.decision(self.agent.start("save document Title | Old"))
        r=self.decision(self.agent.start("save document Title | New"))
        self.assertEqual(r["steps"][0]["status"],"failed")
        self.assertEqual(self.agent.start("read document Title")["steps"][0]["result"]["body"],"Old")
    def test_reminder_due_and_acknowledge(self):
        self.decision(self.agent.start("remind 2020-01-01T09:00:00+05:30 | Call"))
        self.assertEqual(self.agent.snapshot()["reminders"][0]["due_now"],1)
        self.decision(self.agent.start("ack reminder 1"))
        self.assertEqual(self.agent.snapshot()["reminders"][0]["due_now"],0)
    def test_invalid_reminder_timezone_rejected(self):
        with self.assertRaises(ValueError): self.agent.start("remind 2027-01-01T09:00:00 | Call")
        self.assertEqual(self.agent.snapshot()["runs"],[])
    def test_unknown_request_honest(self):
        r=self.agent.start("Please send an email")
        self.assertIn("not been executed",r["steps"][0]["result"]["text"])
    def test_model_cannot_choose_unauthorized_tool(self):
        a=Agent(self.path,planner=lambda _: [step("shell",command="rm -rf /")])
        with self.assertRaises(ValueError):a.start("unknown")
        self.assertEqual(a.snapshot()["runs"],[])
    def test_model_plan_requires_same_approval(self):
        a=Agent(self.path,planner=lambda _: [step("remember",text="model-generated")])
        r=a.start("Remember this"); self.assertEqual(r["steps"][0]["status"],"waiting")
        self.assertEqual(a.snapshot()["notes"],[])
    def test_model_args_extra_field_rejected(self):
        with self.assertRaises(ValueError): validate_plan([step("add_task",title="A",unexpected=True)])
    def test_model_id_bool_rejected(self):
        with self.assertRaises(ValueError):validate_plan([step("complete_task",id=True)])
    def test_bound_steps(self):
        with self.assertRaises(ValueError):self.agent.start("\n".join(["list tasks"]*9))
    def test_request_bounds(self):
        with self.assertRaises(ValueError):self.agent.start("x"*4001)
    def test_audit_records_approval_result(self):
        r=self.decision(self.agent.start("remember hello"))
        self.assertEqual([e["event"] for e in r["events"]],["planned","approval_required","approved","done"])
        self.assertEqual(r["events"][1]["detail"]["args"],{"text":"hello"})
    def test_literal_search_not_sql(self):
        self.decision(self.agent.start("remember Secret"))
        r=self.agent.start("recall ' OR 1=1 --")
        self.assertEqual(r["steps"][0]["result"],[])
    def test_safe_calculator(self):
        self.assertEqual(calculate("(8*12)+25"),121)
        self.assertEqual(calculate("-5 / 2"),-2.5)
    def test_calculator_rejects_code(self):
        for s in ["__import__('os')","1/0","9**999999","(1).__class__","[1]"]:
            with self.subTest(s=s),self.assertRaises(ValueError):calculate(s)
    def test_provider_refuses_nonlocal_http(self):
        with self.assertRaises(ValueError):provider_plan("hello","http://example.com/chat","m")
    def test_provider_validates_mock_response(self):
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def read(self,size):return json.dumps({"choices":[{"message":{"content":json.dumps({"steps":[step("list_tasks")]})}}]}).encode()
        class Mock:
            def open(self,req,timeout):
                data=json.loads(req.data); assert data["messages"][1]["content"]=="show tasks";return Response()
        self.assertEqual(provider_plan("show tasks","https://example.com/v1/chat/completions","mock",opener=Mock()),[step("list_tasks")])
if __name__=="__main__":unittest.main()
