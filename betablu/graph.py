"""Actual LangGraph orchestration on top of transactionally persisted steps.
The SQL database is the authoritative checkpoint. Graph nodes never implicitly
repeat a side effect; approval and the local action commit together.
"""
import json
import secrets
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .agent import TOOLS

class GraphState(TypedDict, total=False):
    rid: str
    position: int
    tool: str
    args: dict
    route: str
    decision: dict

def make_graph(agent, db):
    def check_decision(s):
        if "decision" not in s:
            return {}
        d=s["decision"]
        row=db.execute("SELECT * FROM steps WHERE run_id=? AND position=?",(s["rid"],d["position"])).fetchone()
        if not row or row["status"]!="waiting" or not secrets.compare_digest(row["approval"],d["token"]):
            raise ValueError("Approval is stale or invalid")
        name,args=row["tool"],json.loads(row["args"])
        agent.event(db,s["rid"],d["position"],"approved" if d["approve"] else "denied",{"tool":name,"args":args})
        if d["approve"]:
            agent._perform(db,s["rid"],d["position"],name,args)
        else:
            db.execute("UPDATE steps SET status='denied',approval=NULL WHERE run_id=? AND position=?",(s["rid"],d["position"]))
        return {}
    def select(s):
        row=db.execute("SELECT * FROM steps WHERE run_id=? AND status IN ('queued','waiting','external_pending') ORDER BY position LIMIT 1",(s["rid"],)).fetchone()
        if not row or row["status"] in ("waiting","external_pending"): return {"route":"stop"}
        return {"position":row["position"],"tool":row["tool"],"args":json.loads(row["args"]),
                "route":"gate" if TOOLS[row["tool"]][1] else "execute"}
    def gate(s):
        destination=None
        if s["tool"].startswith("supermemory_"):
            destination={"service":"Supermemory","namespace":agent.memory.namespace if agent.memory else None,"endpoint":agent.memory.base if agent.memory else None}
        db.execute("UPDATE steps SET status='waiting',approval=?,result=? WHERE run_id=? AND position=?",
                   (secrets.token_urlsafe(24),json.dumps({"destination":destination}) if destination else None,s["rid"],s["position"]))
        agent.event(db,s["rid"],s["position"],"approval_required",{"tool":s["tool"],"args":s["args"]})
        return {}
    def execute(s):
        agent._perform(db,s["rid"],s["position"],s["tool"],s["args"])
        return {}
    graph=StateGraph(GraphState)
    graph.add_node("review_decision",check_decision)
    graph.add_node("select_next",select)
    graph.add_node("approval_gate",gate)
    graph.add_node("execute_read",execute)
    graph.add_edge(START,"review_decision")
    graph.add_edge("review_decision","select_next")
    graph.add_conditional_edges("select_next",lambda s:s["route"],{"gate":"approval_gate","execute":"execute_read","stop":END})
    graph.add_edge("execute_read","select_next")
    graph.add_edge("approval_gate",END)
    return graph.compile()

def advance(agent,db,rid,decision=None):
    state={"rid":rid}
    if decision is not None: state["decision"]=decision
    make_graph(agent,db).invoke(state,config={"recursion_limit":40})
