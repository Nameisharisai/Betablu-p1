"use strict";
const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const n=document.createElement(tag); if(text!==undefined)n.textContent=text; if(cls)n.className=cls; return n; };
let token="", active=null, busy=false;
const pluginMenu=$("plugin-menu");
function togglePlugins(open){pluginMenu.hidden=!open;$("plus").setAttribute("aria-expanded",String(open));}
$("plus").addEventListener("click",()=>togglePlugins(pluginMenu.hidden));
$("plugins-nav").addEventListener("click",()=>{document.body.classList.remove("sidebar-open");togglePlugins(true);$("plus").focus();});
pluginMenu.addEventListener("click",e=>{const target=e.target.closest("[data-example]");if(target){fill(target.dataset.example);togglePlugins(false);}});
document.addEventListener("keydown",e=>{if(e.key==="Escape"){togglePlugins(false);document.body.classList.remove("sidebar-open","activity-open");}});
function panel(open){if(innerWidth<=800)document.body.classList.toggle("activity-open",open);else document.body.classList.toggle("panel-closed",!open);}
$("panel-toggle").addEventListener("click",()=>panel(innerWidth<=800?!document.body.classList.contains("activity-open"):document.body.classList.contains("panel-closed")));
$("close-panel").addEventListener("click",()=>panel(false));
$("activity-nav").addEventListener("click",()=>{document.body.classList.remove("sidebar-open");panel(true);});
$("sidebar-toggle").addEventListener("click",()=>document.body.classList.toggle("sidebar-open"));
$("chat-nav").addEventListener("click",()=>document.body.classList.remove("sidebar-open"));
$("new-chat").addEventListener("click",()=>{if(busy)return;active=null;$("run").replaceChildren();$("empty").hidden=false;$("request").value="";$("request-status").textContent="";$("activity-events").replaceChildren(el("p","Agent actions will appear here.","muted"));document.body.classList.remove("sidebar-open");$("request").focus();});
async function api(path,data){
  const options=data?{method:"POST",headers:{"Content-Type":"application/json","X-BetaBlu-CSRF":token},body:JSON.stringify(data)}:{};
  const response=await fetch(path,options); const result=await response.json();
  if(!response.ok)throw Error(result.error||"Request failed");
  return result;
}
function showError(e){$("request-status").textContent=e.message;$("request-status").className="error";}
function fill(text){if($("request").disabled)return;$("request").value=text;$("request").focus();}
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
 const s=await api("/api/state");$("mode").textContent=s.mode==="reasoning"?"AI reasoning":s.mode==="model"?"Model planner":"Local fallback";
 $("composer-note").textContent=s.mode==="reasoning"?"AI reasoning enabled. Consequential actions require approval.":"Local fallback: use the suggested commands, or configure an AI model for conversation.";
 const fields={tasks:s.tasks,notes:s.notes,reminders:s.reminders,documents:s.documents,history:s.runs};
 for(const [id,items] of Object.entries(fields)){
  const root=$(id);root.replaceChildren();
  for(const item of items){
   if(id==="history"){root.append(button(item.request,async()=>{try{render(await api("/api/runs/"+item.id));document.body.classList.remove("sidebar-open");}catch(e){showError(e);}},"secondary history-row"));continue;}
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
 active=run.id;$("empty").hidden=true;const root=$("run");
 const user=el("div",run.request,"user-message");
 const assistant=el("div",undefined,"assistant-message"), body=el("div",undefined,"assistant-body");
 assistant.append(el("span","β","agent-avatar"),body);root.replaceChildren(user,assistant);
 const finished=run.status==="finished";
 const failed=run.steps.some(s=>s.status==="failed"),denied=run.steps.some(s=>s.status==="denied");
 const summary=finished?(failed?"I finished the run, but one or more actions failed.":denied?"I respected your decision and did not perform the denied action.":"Done. Here are the verified results."):"I have a plan. Please review and approve the action before I continue.";
 const final=run.steps.at(-1);const direct=final?.tool==="answer"&&final.status==="done"&&final.result?.text;
 body.append(el("p",direct?final.result.text:summary),el("span",finished?"Finished":"Needs approval","badge"));
 const events=$("activity-events");events.replaceChildren();
 for(const e of run.events){const row=el("div",undefined,"event");row.append(el("strong",e.event.replaceAll("_"," ")),el("time",new Date(e.created).toLocaleTimeString()),el("div",e.detail.tool?e.detail.tool.replaceAll("_"," "):"Run "+(e.position!==null?"step "+e.position:"created")));events.append(row);}

 for(const step of run.steps){
  if(direct && step===final)continue;
  const card=el("article",undefined,"step "+step.status);
  const title=el("h3",`Step ${step.position} · ${step.tool.replaceAll("_"," ")}`);title.append(el("span",step.status,"badge"));card.append(title);
  for(const [key,value] of Object.entries(step.args))card.append(el("div",key.replaceAll("_"," ")+": "+(typeof value==="object"?JSON.stringify(value):String(value)),"step-detail"));
  if(step.result!==null){
   let output;
   if(Array.isArray(step.result))output=step.result.length?step.result.map(item=>item.title||item.text||JSON.stringify(item)).join("\n"):"No records found.";
   else if(step.result.error)output=step.result.error;
   else if(step.result.text!==undefined)output=step.result.text;
   else if(step.result.answer!==undefined)output="Answer: "+step.result.answer;
   else if(step.result.saved_note)output="Saved memory #"+step.result.saved_note;
   else if(step.result.task_id)output="Task created (#"+step.result.task_id+")";
   else if(step.result.document_id)output="Saved document: "+step.result.title+(step.result.sent===false?" (not sent)":"");
   else if(step.result.body)output=step.result.title+"\n"+step.result.body;
   else if(step.result.destination)output="Destination: "+JSON.stringify(step.result.destination);
   else output=JSON.stringify(step.result);
   card.append(el("div",output,"step-result"));
  }
  const raw=el("details",undefined,"raw");raw.append(el("summary","Technical details"),el("pre",JSON.stringify({arguments:step.args,result:step.result},null,2)));card.append(raw);
  if(step.status==="waiting"){
   const actions=el("div",undefined,"actions");actions.append(el("span","Review the exact arguments before approving.","muted"));
   const decide=async approve=>{
    if(busy)return;busy=true;for(const b of actions.querySelectorAll("button"))b.disabled=true;
    try{const updated=await api("/api/decision",{run_id:run.id,position:step.position,token:step.approval,approve});await refresh();busy=false;render(updated);}
    catch(e){showError(e);try{const updated=await api("/api/runs/"+run.id);busy=false;render(updated);}catch{}}
    finally{busy=false;}
   };
   actions.append(button("Approve once",()=>decide(true),""),button("Deny",()=>decide(false),"deny"));card.append(actions);
  }
  body.append(card);
 }
 const details=el("details");details.append(el("summary","Audit events ("+run.events.length+")"),el("pre",JSON.stringify(run.events,null,2)));body.append(details);
}
$("ask").addEventListener("submit",async event=>{
 event.preventDefault();if(busy)return;const submitted=$("request").value;if(!submitted.trim())return;busy=true;$("submit").disabled=true;$("request").disabled=true;$("request-status").textContent="Thinking…";
 try{const updated=await api("/api/runs",{request:submitted});$("request-status").textContent="";if($("request").value===submitted)$("request").value="";$("request-status").className="muted";await refresh();busy=false;render(updated);}
 catch(err){showError(err);}finally{busy=false;$("submit").disabled=false;$("request").disabled=false;}
});
(async()=>{try{const session=await api("/api/session");token=session.token;await refresh();setInterval(()=>{if(!busy)refresh().catch(()=>{});},15000);}catch(e){showError(e);}})();
