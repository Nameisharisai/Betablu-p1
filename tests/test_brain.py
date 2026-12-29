import json
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from betablu.brain import BrainAgent,ChatBrain,GroqSDKOpener,tool_schema
from betablu.api import create_app

class ScriptedBrain:
    model="test-model";url="http://127.0.0.1:1234/v1/chat/completions"
    def __init__(self,results):self.results=list(results);self.request_messages=[]
    def next(self,messages,tools):
        self.request_messages.append(json.loads(json.dumps(messages)))
        if not self.results:raise ValueError("unexpected call")
        return self.results.pop(0)

def call(name,args,ident="call_1"):return {"kind":"tool","tool":name,"args":args,"call_id":ident}
def answer(text):return {"kind":"answer","text":text}

class BrainTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"brain.db"
    def tearDown(self):self.tmp.cleanup()
    def test_general_natural_language_answer(self):
        b=ScriptedBrain([answer("Hello there!")]);a=BrainAgent(self.path,b)
        r=a.start("Hello");self.assertEqual(r["status"],"finished");self.assertEqual(r["steps"][0]["result"]["text"],"Hello there!")
    def test_actual_result_feedback_and_dynamic_tool_choice(self):
        b=ScriptedBrain([call("calculate",{"expression":"6*7"}),call("add_task",{"title":"Review result 42"},"next"),answer("Task created.")])
        a=BrainAgent(self.path,b);r=a.start("Calculate and make a task.")
        self.assertEqual(r["steps"][0]["result"]["answer"],42)
        self.assertEqual(r["steps"][1]["status"],"waiting")
        self.assertEqual(len(b.request_messages),2)
        self.assertEqual(json.loads(b.request_messages[1][-1]["content"])["result"]["answer"],42)
        self.assertEqual(a.snapshot()["tasks"],[])
        s=r["steps"][1];out=a.decide(r["id"],s["position"],s["approval"],True)
        self.assertEqual(out["status"],"finished");self.assertEqual(out["steps"][-1]["result"]["text"],"Task created.")
        self.assertEqual(json.loads(b.request_messages[2][-1]["content"])["result"]["task_id"],1)
        self.assertEqual(a.snapshot()["tasks"][0]["title"],"Review result 42")
    def test_denial_fed_back_no_change(self):
        b=ScriptedBrain([call("remember",{"text":"secret"}),answer("I did not save it.")]);a=BrainAgent(self.path,b)
        r=a.start("Remember this");s=r["steps"][0]
        out=a.decide(r["id"],s["position"],s["approval"],False)
        self.assertEqual(out["steps"][0]["status"],"denied")
        self.assertEqual(json.loads(b.request_messages[-1][-1]["content"])["status"],"denied")
        self.assertEqual(a.snapshot()["notes"],[])
    def test_unknown_tool_refused(self):
        a=BrainAgent(self.path,ScriptedBrain([call("shell",{"command":"bad"})]))
        r=a.start("Do something unsupported");self.assertEqual(r["steps"][0]["status"],"failed")
    def test_provider_failure_no_tool(self):
        a=BrainAgent(self.path,ScriptedBrain([]));r=a.start("Hello");self.assertEqual(r["steps"][0]["status"],"failed")
        self.assertEqual(a.snapshot()["notes"],[])
    def test_restart_approved_step_resumes(self):
        a=BrainAgent(self.path,ScriptedBrain([call("add_task",{"title":"Resume"})]));r=a.start("Add a task");s=r["steps"][0]
        b=ScriptedBrain([answer("Saved.")]);a=BrainAgent(self.path,b)
        out=a.decide(r["id"],s["position"],s["approval"],True)
        self.assertEqual(out["steps"][-1]["result"]["text"],"Saved.")
        self.assertEqual(a.snapshot()["tasks"][0]["title"],"Resume")
    def test_budget_bounds_run(self):
        b=ScriptedBrain([call("calculate",{"expression":"1+1"},f"call{i}") for i in range(9)])
        a=BrainAgent(self.path,b);r=a.start("Loop")
        self.assertLessEqual(len(r["steps"]),8);self.assertEqual(len(b.request_messages),7)
        self.assertIn("budget",r["steps"][-1]["result"]["text"])
    def test_api_brain_real_fastapi(self):
        a=BrainAgent(self.path,ScriptedBrain([answer("Hello BetaBlu user.")]))
        with TestClient(create_app(a),base_url="http://127.0.0.1:8765") as client:
            t=client.get("/api/session").json();self.assertEqual(t["mode"],"reasoning")
            r=client.post("/api/runs",json={"request":"Hello"},headers={"X-BetaBlu-CSRF":t["token"]})
            self.assertEqual(r.status_code,201);self.assertEqual(r.json()["steps"][0]["result"]["text"],"Hello BetaBlu user.")
    def test_chat_completions_contract_mock(self):
        observed=[]
        class Response:
            def __enter__(self):return self
            def __exit__(self,*a):return False
            def read(self,n):return b'{"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[{"id":"c1","type":"function","function":{"name":"calculate","arguments":"{\\"expression\\":\\"1+2\\"}"}}]}}]}'
        class Opener:
            def open(self,req,timeout):
                observed.append((req.full_url,json.loads(req.data),req.get_header("Authorization")));return Response()
        b=ChatBrain("https://example.test/v1/chat/completions","t","demo-key",opener=Opener())
        r=b.next([{"role":"user","content":"What is 1+2?"}],tool_schema())
        self.assertEqual(r["tool"],"calculate");self.assertEqual(r["args"]["expression"],"1+2")
        self.assertEqual(observed[0][2],"Bearer demo-key")
        self.assertFalse(observed[0][1]["parallel_tool_calls"])
        self.assertNotIn("demo-key",json.dumps(observed[0][1]))
    def test_groq_sdk_preserves_tool_validation(self):
        from unittest.mock import Mock
        client=Mock()
        client.chat.completions.create.return_value.model_dump_json.return_value=json.dumps(
            {"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[{"id":"g1","type":"function","function":{"name":"calculate","arguments":json.dumps({"expression":"6*7"})}}]}}]})
        brain=ChatBrain("https://api.groq.com/openai/v1/chat/completions","openai/gpt-oss-120b","dummy",
                        opener=GroqSDKOpener("dummy",client))
        result=brain.next([{"role":"user","content":"calculate 6*7"}],tool_schema())
        self.assertEqual(result["tool"],"calculate")
        payload=client.chat.completions.create.call_args.kwargs
        self.assertEqual(payload["reasoning_effort"],"low")
        self.assertEqual(payload["reasoning_format"],"hidden")
        self.assertFalse(payload["parallel_tool_calls"])
        self.assertNotIn("dummy",json.dumps(payload))
        client.chat.completions.create.side_effect=RuntimeError("private request details")
        with self.assertRaises(ValueError) as exc:
            brain.next([{"role":"user","content":"hello"}],tool_schema())
        self.assertNotIn("private request details",str(exc.exception))
    def test_default_no_remote_memory_tools(self):
        self.assertFalse(any(x["function"]["name"].startswith("supermemory") for x in tool_schema(False)))

    def test_openrouter_rejects_paid_model(self):
        with self.assertRaises(ValueError):
            ChatBrain("https://openrouter.ai/api/v1/chat/completions","openai/gpt-oss-20b","key")
    def test_openrouter_free_only_request(self):
        captured=[]
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def read(self,n):return b'{"choices":[{"finish_reason":"stop","message":{"content":"Hello"}}]}'
        class Opener:
            def open(self,req,timeout):
                captured.append(json.loads(req.data));return Response()
        provider=ChatBrain("https://openrouter.ai/api/v1/chat/completions","openai/gpt-oss-20b:free","example-key",opener=Opener())
        answer=provider.next([{"role":"user","content":"hello"}],tool_schema())
        self.assertEqual(answer["text"],"Hello")
        self.assertEqual(captured[0]["provider"]["max_price"],{"prompt":0,"completion":0,"request":0})
        self.assertEqual(captured[0]["models"],["openai/gpt-oss-20b:free"])
        self.assertNotIn("parallel_tool_calls",captured[0])
        self.assertNotIn("max_completion_tokens",captured[0])
        self.assertEqual(captured[0]["max_tokens"],4096)
        glm=ChatBrain("https://openrouter.ai/api/v1/chat/completions","z-ai/glm-5.3:free","example-key",opener=Opener())
        glm.next([{"role":"user","content":"hello"}],tool_schema())
        self.assertEqual(captured[1]["reasoning"],{"effort":"low"})
        self.assertTrue(captured[1]["provider"]["require_parameters"])
