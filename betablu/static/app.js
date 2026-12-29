"use strict";
const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const n=document.createElement(tag); if(text!==undefined)n.textContent=text; if(cls)n.className=cls; return n; };
let token="", active=null, busy=false;
async function api(path,data){
  const options=data?{method:"POST",headers:{"Content-Type":"application/json","X-BetaBlu-CSRF":token},body:JSON.stringify(data)}:{};
  const response=await fetch(path,options); const result=await response.json();
  if(!response.ok)throw Error(result.error||"Request failed");
  return result;
}
function showError(e){$("request-status").textContent=e.message;$("request-status").className="error";}
function fill(text){$("request").value=text;$("request").focus();}
function button(text,click,cls="secondary"){const b=el("button",text,cls);b.type="button";b.addEventListener("click",click);return b;}
const examples=[
 ["Plan interview","add task Prepare for my Google interview\nremember I prefer English practice\nlist tasks"],
 ["Recall memory","recall"],
 ["Calculate","calculate (8 * 12) + 25"],
 ["Draft an email","draft email Recruiter follow-up | Hello, I am following up on my application. Thank you."],
 ["Set a reminder",()=>{const due=new Date(Date.now()+3600000).toISOString();return "remind "+due+" | Review my applications";}],
 ["Save a document","save document Interview checklist | Read the job description, rehearse examples and prepare questions."]
];
for(const [title,value] of examples)$("examples").append(button(title,()=>fill(typeof value==="function"?value():value)));
async function refresh(){
 const s=await api("/api/state");$("mode").textContent=s.mode==="model"?"Model planner":"Offline planner";
 const fields={tasks:s.tasks,notes:s.notes,reminders:s.reminders,documents:s.documents,history:s.runs};
 for(const [id,items] of Object.entries(fields)){
  const root=$(id);root.replaceChildren();
  for(const item of items){
   if(id==="history"){root.append(button(item.request,async()=>{try{render(await api("/api/runs/"+item.id));}catch(e){showError(e);}},"secondary history-row"));continue;}
   const row=el("div",undefined,"row");
   if(id==="tasks"){row.append(el("span",`#${item.id} · ${item.title}`,item.done?"complete":""));if(!item.done)row.append(el("br"),button("Complete…",()=>fill("complete task "+item.id)));}
   if(id==="notes")row.append(el("span",item.text));
   if(id==="reminders"){row.append(el("span",`#${item.id} · ${item.title}`,item.due_now?"due":""),el("br"),el("span",new Date(item.due).toLocaleString()+(item.ack?" · Acknowledged":item.due_now?" · Due now":""),"muted"));if(!item.ack)row.append(el("br"),button("Acknowledge…",()=>fill("ack reminder "+item.id)));}
   if(id==="documents")row.append(button(item.title,()=>fill("read document "+item.title)),el("div",item.kind.replace("_"," "),"muted"));
   root.append(row);
  }
 }
}
function render(run){
 active=run.id;$("empty").hidden=true;const root=$("run");root.replaceChildren(el("p",run.request),el("span",run.status==="waiting"?"Needs approval":"Finished","pill"));
 for(const step of run.steps){
  const card=el("article",undefined,"step "+step.status);
  const title=el("h3",`Step ${step.position} · ${step.tool.replaceAll("_"," ")}`);title.append(el("span",step.status,"badge"));card.append(title,el("pre",JSON.stringify(step.args,null,2)));
  if(step.result!==null)card.append(el("pre",JSON.stringify(step.result,null,2)));
  if(step.status==="waiting"){
   const actions=el("div",undefined,"actions");actions.append(el("span","Review the exact arguments before approving.","muted"));
   const decide=async approve=>{
    if(busy)return;busy=true;for(const b of actions.querySelectorAll("button"))b.disabled=true;
    try{render(await api("/api/decision",{run_id:run.id,position:step.position,token:step.approval,approve}));await refresh();}
    catch(e){showError(e);try{render(await api("/api/runs/"+run.id));}catch{}}
    finally{busy=false;}
   };
   actions.append(button("Approve once",()=>decide(true),""),button("Deny",()=>decide(false),"deny"));card.append(actions);
  }
  root.append(card);
 }
 const details=el("details");details.append(el("summary","Audit events ("+run.events.length+")"),el("pre",JSON.stringify(run.events,null,2)));root.append(details);
}
$("ask").addEventListener("submit",async event=>{
 event.preventDefault();if(busy)return;busy=true;$("submit").disabled=true;$("request-status").textContent="Planning…";
 try{render(await api("/api/runs",{request:$("request").value}));$("request-status").textContent="Plan saved";$("request-status").className="muted";await refresh();}
 catch(err){showError(err);}finally{busy=false;$("submit").disabled=false;}
});
(async()=>{try{const session=await api("/api/session");token=session.token;await refresh();setInterval(()=>{if(!busy)refresh().catch(()=>{});},15000);}catch(e){showError(e);}})();
