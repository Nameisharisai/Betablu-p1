"""Bounded planner and transactional tool runtime; no arbitrary code execution."""
import ast
import datetime as dt
import json
import math
import operator
import os
import re
import secrets
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

MAX_STEPS = 8
MAX_REQUEST = 4000
MAX_BODY = 12000
UTC = dt.timezone.utc

# Exact required argument keys, and whether a human must approve execution.
TOOLS = {
    "remember": ({"text"}, True),
    "supermemory_store": ({"text"}, True),
    "supermemory_search": ({"query"}, True),
    "recall": ({"query"}, False),
    "add_task": ({"title"}, True),
    "list_tasks": (set(), False),
    "complete_task": ({"id"}, True),
    "set_reminder": ({"title", "due"}, True),
    "list_reminders": (set(), False),
    "ack_reminder": ({"id"}, True),
    "save_document": ({"title", "body"}, True),
    "read_document": ({"title"}, False),
    "list_documents": (set(), False),
    "calculate": ({"expression"}, False),
    "draft_email": ({"title", "body"}, True),
    "answer": ({"text"}, False),
}

def now():
    return dt.datetime.now(UTC).isoformat(timespec="seconds")

def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def parse_due(value):
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        raise ValueError("Reminder needs ISO 8601 date/time with timezone, e.g. 2027-01-01T09:00:00+05:30") from None
    if parsed.tzinfo is None:
        raise ValueError("Reminder time must include a timezone")
    return parsed.astimezone(UTC).isoformat(timespec="seconds")

def validate_plan(plan):
    if not isinstance(plan, list) or not 1 <= len(plan) <= MAX_STEPS:
        raise ValueError("Plan must contain 1–8 steps")
    clean = []
    for step in plan:
        if not isinstance(step, dict) or set(step) != {"tool", "args"}:
            raise ValueError("Each step must contain exactly tool and args")
        name, args = step["tool"], step["args"]
        if not isinstance(name, str) or name not in TOOLS:
            raise ValueError("Unrecognized tool")
        keys, _ = TOOLS[name]
        if not isinstance(args, dict) or set(args) != keys:
            raise ValueError(f"Incorrect arguments for {name}")
        args = dict(args)
        for key, val in args.items():
            if key == "id":
                if type(val) is not int or not 1 <= val <= 2**31-1:
                    raise ValueError("ID must be a positive integer")
            else:
                limit = MAX_BODY if key == "body" else 300 if key == "title" else MAX_REQUEST
                if not isinstance(val, str) or len(val) > limit or (not val.strip() and key != "query"):
                    raise ValueError(f"Invalid {key}")
                args[key] = val.strip()
        if name == "set_reminder":
            args["due"] = parse_due(args["due"])
        clean.append({"tool": name, "args": args})
    return clean

def step(name, **args):
    return {"tool": name, "args": args}

def offline_plan(text):
    """Explicit, predictable command grammar. Unknown requests do not pretend to work."""
    plan = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        low = line.lower()
        if low.startswith("supermemory store "):
            plan.append(step("supermemory_store",text=line[18:]))
        elif low.startswith("supermemory search "):
            plan.append(step("supermemory_search",query=line[19:]))
        elif low.startswith("remember "):
            plan.append(step("remember", text=line[9:].strip()))
        elif low == "recall" or low.startswith("recall "):
            plan.append(step("recall", query=line[6:].strip()))
        elif low.startswith("add task "):
            plan.append(step("add_task", title=line[9:].strip()))
        elif low.startswith("complete task "):
            val = line[14:].strip()
            if not val.isdigit():
                raise ValueError("Use: complete task 1")
            plan.append(step("complete_task", id=int(val)))
        elif low in {"list tasks", "show tasks", "what are my tasks?"}:
            plan.append(step("list_tasks"))
        elif low.startswith("remind "):
            due, sep, title = line[7:].partition(" | ")
            if not sep:
                raise ValueError("Use: remind 2027-01-01T09:00:00+05:30 | call recruiter")
            plan.append(step("set_reminder", title=title, due=due))
        elif low in {"list reminders", "show reminders"}:
            plan.append(step("list_reminders"))
        elif low.startswith("ack reminder "):
            val = line[13:].strip()
            if not val.isdigit():
                raise ValueError("Use: ack reminder 1")
            plan.append(step("ack_reminder", id=int(val)))
        elif low.startswith(("save document ", "draft email ")):
            draft = low.startswith("draft email ")
            title, sep, body = line[12 if draft else 14:].partition(" | ")
            if not sep:
                raise ValueError("Use: save document Title | Body (or draft email Subject | Body)")
            plan.append(step("draft_email" if draft else "save_document", title=title, body=body))
        elif low.startswith("read document "):
            plan.append(step("read_document", title=line[14:]))
        elif low == "list documents":
            plan.append(step("list_documents"))
        elif low.startswith("calculate "):
            plan.append(step("calculate", expression=line[10:]))
        else:
            return [step("answer", text="Offline mode supports the example commands. Configure a language model for flexible natural-language planning. This request has not been executed.")]
    return validate_plan(plan)

def provider_plan(text, url, model, key="", opener=None):
    """Optional operator-configured Chat Completions-compatible planner.
    Sends the request, not the workspace or secrets from the database.
    """
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" and not (u.scheme == "http" and u.hostname in {"localhost", "127.0.0.1", "::1"}):
        raise ValueError("Planner endpoint must use HTTPS or local loopback HTTP")
    if u.username or u.password or u.fragment or u.query:
        raise ValueError("Invalid planner endpoint")
    if not model:
        raise ValueError("BETABLU_MODEL is required")
    catalog = {name: sorted(keys) for name, (keys, _) in TOOLS.items()}
    prompt = ("Convert the request into a JSON object {steps:[{tool:string,args:object}]}. "
              "Use only supplied tools and exact argument keys; maximum 8 steps. "
              "Never claim actions are complete. Use answer for unsupported requests. "
              "Email drafts are local documents, not sent. Reminder due must include timezone. "
              f"Current UTC time: {now()}. Tool schema: {encoded(catalog)}")
    body = encoded({"model": model, "messages": [{"role": "system", "content": prompt},
               {"role": "user", "content": text}], "temperature": 0}).encode()
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    try:
        with (opener or urllib.request.build_opener(NoRedirect())).open(req, timeout=25) as response:
            raw = response.read(131073)
        if len(raw) > 131072:
            raise ValueError("Planner response exceeds limit")
        content = json.loads(raw)["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        if not isinstance(parsed, dict) or set(parsed) != {"steps"}:
            raise ValueError("Invalid planner response")
        return validate_plan(parsed["steps"])
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Model planner failed; no tools were executed") from exc

def calculate(expression):
    """Small arithmetic grammar (no imports, names, functions, attributes, or exponentiation)."""
    if len(expression) > 160:
        raise ValueError("Expression is too long")
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv}
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError:
        raise ValueError("Invalid arithmetic") from None
    if sum(1 for _ in ast.walk(tree)) > 48:
        raise ValueError("Expression is too complex")
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
            result = node.value
        elif isinstance(node, ast.UnaryOp) and type(node.op) in {ast.UAdd, ast.USub}:
            result = visit(node.operand) * (1 if isinstance(node.op, ast.UAdd) else -1)
        elif isinstance(node, ast.BinOp) and type(node.op) in ops:
            result = ops[type(node.op)](visit(node.left), visit(node.right))
        else:
            raise ValueError("Only basic arithmetic is allowed")
        if abs(result) > 10**15 or not math.isfinite(result):
            raise ValueError("Result outside supported range")
        return result
    try:
        return visit(tree.body)
    except ZeroDivisionError:
        raise ValueError("Cannot divide by zero") from None

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, request TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS steps(run_id TEXT NOT NULL REFERENCES runs(id), position INTEGER NOT NULL,
 tool TEXT NOT NULL, args TEXT NOT NULL, status TEXT NOT NULL, result TEXT, approval TEXT,
 PRIMARY KEY(run_id,position));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,run_id TEXT NOT NULL,position INTEGER,
 event TEXT NOT NULL,detail TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS external_jobs(run_id TEXT NOT NULL,position INTEGER NOT NULL,status TEXT NOT NULL,
 tool TEXT NOT NULL,args TEXT NOT NULL,operation_id TEXT NOT NULL UNIQUE,PRIMARY KEY(run_id,position));
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,text TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,title TEXT NOT NULL,done INTEGER NOT NULL DEFAULT 0,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY,title TEXT NOT NULL,due TEXT NOT NULL,ack INTEGER NOT NULL DEFAULT 0,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY,title TEXT NOT NULL UNIQUE,body TEXT NOT NULL,kind TEXT NOT NULL,created TEXT NOT NULL);
"""

class Agent:
    def __init__(self, path, planner=None, memory=None):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.planner = planner
        from .memory import Supermemory
        self.memory = memory if memory is not None else Supermemory.from_env()
        with self.connect() as db:
            db.executescript(SCHEMA)
        if self.path != ":memory:":
            os.chmod(self.path, 0o600)
    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            yield db
        finally:
            db.close()
    @contextmanager
    def transaction(self):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise
    @property
    def mode(self):
        return "model" if self.planner or os.getenv("BETABLU_MODEL_URL") else "offline"
    def plan(self, request):
        if not isinstance(request, str) or not request.strip() or len(request) > MAX_REQUEST:
            raise ValueError("Request must be 1–4000 characters")
        if self.planner:
            return validate_plan(self.planner(request))
        url = os.getenv("BETABLU_MODEL_URL")
        if url:
            return provider_plan(request, url, os.getenv("BETABLU_MODEL", ""), os.getenv("BETABLU_MODEL_KEY", ""))
        return offline_plan(request)
    def event(self, db, rid, pos, event, detail):
        db.execute("INSERT INTO events(run_id,position,event,detail,created) VALUES(?,?,?,?,?)",
                   (rid,pos,event,encoded(detail),now()))
    def start(self, request):
        plan = self.plan(request)  # validation precedes any write or tool execution
        rid = secrets.token_hex(12)
        with self.transaction() as db:
            db.execute("INSERT INTO runs VALUES(?,?,?)",(rid,request.strip(),now()))
            for pos, item in enumerate(plan,1):
                db.execute("INSERT INTO steps(run_id,position,tool,args,status) VALUES(?,?,?,?,?)",
                           (rid,pos,item["tool"],encoded(item["args"]),"queued"))
            self.event(db,rid,None,"planned",{"steps":len(plan),"mode":self.mode})
            self._advance(db,rid)
        return self.get_run(rid)
    def _advance(self, db, rid):
        from .graph import advance
        advance(self,db,rid)
    def _perform(self, db, rid, pos, name, args):
        if name.startswith("supermemory_") and self.memory is not None:
            row=db.execute("SELECT result FROM steps WHERE run_id=? AND position=?",(rid,pos)).fetchone()
            target=(json.loads(row["result"] or "{}").get("destination") or {})
            if target.get("namespace")!=self.memory.namespace or target.get("endpoint")!=self.memory.base:
                result={"error":"The memory destination changed since approval; create a new request"}
                db.execute("UPDATE steps SET status='failed',approval=NULL,result=? WHERE run_id=? AND position=?",(encoded(result),rid,pos))
                self.event(db,rid,pos,"failed",result)
                return
            operation_id=f"betablu-{rid}-{pos}"
            db.execute("INSERT INTO external_jobs VALUES(?,?,?,?,?,?)",(rid,pos,"queued",name,encoded({"args":args,"destination":target}),operation_id))
            db.execute("UPDATE steps SET status='external_pending',approval=NULL,result=? WHERE run_id=? AND position=?",
                       (encoded({"queued_for": "Supermemory", "operation_id":operation_id}),rid,pos))
            self.event(db,rid,pos,"external_queued",{"tool":name,"id":operation_id})
            return
        db.execute("SAVEPOINT tool")
        try:
            value = self._tool(db,name,args)
            status = "done"
            db.execute("RELEASE tool")
        except (ValueError, sqlite3.IntegrityError) as exc:
            db.execute("ROLLBACK TO tool")
            db.execute("RELEASE tool")
            value, status = {"error": str(exc) if isinstance(exc,ValueError) else "Record already exists or is invalid"}, "failed"
        db.execute("UPDATE steps SET status=?,result=?,approval=NULL WHERE run_id=? AND position=?",
                   (status,encoded(value),rid,pos))
        self.event(db,rid,pos,status,{"tool":name,"result":value})
    def decide(self, rid, pos, token, approve):
        if type(pos) is not int or type(approve) is not bool or not isinstance(token,str):
            raise ValueError("Invalid decision")
        from .graph import advance
        with self.transaction() as db:
            advance(self,db,rid,{"position":pos,"token":token,"approve":approve})
        self.dispatch_memory(rid)
        return self.get_run(rid)
    def dispatch_memory(self, rid):
        """Claim approved outbox job before external call, never retry unknown outcomes."""
        with self.transaction() as db:
            job=db.execute("SELECT * FROM external_jobs WHERE run_id=? AND status='queued' ORDER BY position LIMIT 1",(rid,)).fetchone()
            if not job:return
            job=dict(job)
            if self.memory is None:return
            payload=json.loads(job["args"])
            if payload["destination"].get("namespace")!=self.memory.namespace or payload["destination"].get("endpoint")!=self.memory.base:
                return
            pos=job["position"]
            db.execute("UPDATE external_jobs SET status='in_flight' WHERE run_id=? AND position=?",(rid,pos))
            self.event(db,rid,pos,"external_in_flight",{"id":job["operation_id"]})
        try:
            result=self.memory.execute(job["tool"],payload["args"],job["operation_id"])
            status="done"
        except Exception:
            result={"error":"Supermemory outcome unknown or failed; it will not be retried automatically","operation_id":job["operation_id"]}
            status="failed"
        with self.transaction() as db:
            db.execute("UPDATE external_jobs SET status=? WHERE run_id=? AND position=?",(status,rid,pos))
            db.execute("UPDATE steps SET status=?,result=? WHERE run_id=? AND position=?",(status,encoded(result),rid,pos))
            self.event(db,rid,pos,"external_"+status,result)
            self._advance(db,rid)
    def _tool(self, db, name, args):
        def rows(sql, params=()):
            return [dict(r) for r in db.execute(sql,params)]
        if name.startswith("supermemory_"):
            raise ValueError("Supermemory is not enabled. Local memory remains available.")
        if name == "remember":
            cursor=db.execute("INSERT INTO notes(text,created) VALUES(?,?)",(args["text"],now()))
            return {"saved_note":cursor.lastrowid}
        if name == "recall":
            return rows("SELECT * FROM notes WHERE instr(lower(text),lower(?))>0 ORDER BY id DESC LIMIT 30",(args["query"],))
        if name == "add_task":
            cursor=db.execute("INSERT INTO tasks(title,created) VALUES(?,?)",(args["title"],now()))
            return {"task_id":cursor.lastrowid}
        if name == "list_tasks":
            return rows("SELECT * FROM tasks ORDER BY done,id DESC LIMIT 100")
        if name == "complete_task":
            result=db.execute("UPDATE tasks SET done=1 WHERE id=? AND done=0",(args["id"],))
            if not result.rowcount: raise ValueError("Task not found or already complete")
            return {"completed_task":args["id"]}
        if name == "set_reminder":
            cursor=db.execute("INSERT INTO reminders(title,due,created) VALUES(?,?,?)",(args["title"],args["due"],now()))
            return {"reminder_id":cursor.lastrowid,"due":args["due"]}
        if name == "list_reminders":
            return rows("SELECT *, (ack=0 AND due<=?) AS due_now FROM reminders ORDER BY ack,due LIMIT 100",(now(),))
        if name == "ack_reminder":
            result=db.execute("UPDATE reminders SET ack=1 WHERE id=? AND ack=0",(args["id"],))
            if not result.rowcount: raise ValueError("Reminder not found or already acknowledged")
            return {"acknowledged_reminder":args["id"]}
        if name in {"save_document","draft_email"}:
            cursor=db.execute("INSERT INTO documents(title,body,kind,created) VALUES(?,?,?,?)",
                               (args["title"],args["body"],"email_draft" if name=="draft_email" else "note",now()))
            return {"document_id":cursor.lastrowid,"title":args["title"],"sent":False}
        if name == "read_document":
            result=rows("SELECT * FROM documents WHERE title=?",(args["title"],))
            if not result: raise ValueError("Document not found")
            return result[0]
        if name=="list_documents":
            return rows("SELECT id,title,kind,created FROM documents ORDER BY id DESC LIMIT 100")
        if name=="calculate":
            return {"answer":calculate(args["expression"])}
        if name=="answer":
            return {"text":args["text"]}
        raise ValueError("Unknown tool")
    def get_run(self,rid):
        with self.connect() as db:
            run=db.execute("SELECT * FROM runs WHERE id=?",(rid,)).fetchone()
            if not run: raise ValueError("Unknown run")
            steps=[]
            for row in db.execute("SELECT * FROM steps WHERE run_id=? ORDER BY position",(rid,)):
                item=dict(row)
                item["args"]=json.loads(item["args"])
                item["result"]=json.loads(item["result"]) if item["result"] is not None else None
                steps.append(item)
            events=[dict(row) for row in db.execute("SELECT * FROM events WHERE run_id=? ORDER BY id",(rid,))]
            for e in events: e["detail"]=json.loads(e["detail"])
            status="waiting" if any(s["status"] in ("waiting","queued","external_pending") for s in steps) else "finished"
            return {**dict(run),"steps":steps,"events":events,"status":status}
    def snapshot(self):
        with self.connect() as db:
            def read(sql,params=()): return [dict(x) for x in db.execute(sql,params)]
            return {"mode":self.mode,"supermemory":self.memory is not None,"runs":read("SELECT * FROM runs ORDER BY created DESC,rowid DESC LIMIT 30"),
                    "tasks":read("SELECT * FROM tasks ORDER BY done,id DESC LIMIT 100"),
                    "notes":read("SELECT * FROM notes ORDER BY id DESC LIMIT 30"),
                    "reminders":read("SELECT *, (ack=0 AND due<=?) AS due_now FROM reminders ORDER BY ack,due LIMIT 100",(now(),)),
                    "documents":read("SELECT id,title,kind,created FROM documents ORDER BY id DESC LIMIT 100")}
