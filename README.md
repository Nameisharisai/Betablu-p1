# BetaBlu — Personal Agent Workspace

**Make requests. Inspect the plan. Approve actions. Keep the evidence.**

BetaBlu is a local-first personal agent prototype inspired by the interaction patterns of a dependable digital assistant. It replaces the disconnected chat, coding, research and billing experiment with a working, bounded agent runtime. It is an original AI-assisted rebuild. It is not OpenAI Dot, does not use Dot internals, and is not a general-purpose computer-control system.

## Start in 60 seconds

Python **3.10+** is the only dependency. From this branch's root:

```sh
python -m unittest discover -s tests -v
python -m betablu
```

Open **http://127.0.0.1:8765/**. No model key, subscription, database server, or npm installation is required.

On Windows, use `py -3 -m betablu` if `python` is not installed as a command.

Click **Plan interview**, then **Plan & run**. The agent plans three steps. Review the exact task title, approve creation, review and approve the memory entry, then inspect the automatically executed task-list result. Reload the page: task and memory persist. Deny a proposed write to see that it never occurs.

## What genuinely works

| Capability | Behavior |
|---|---|
| Memory | Save notes with approval and recall by literal text search. |
| Tasks | Add, list and complete persistent tasks. |
| Reminders | Record a time with its timezone, list due reminders, and acknowledge them; reminders appear in the open dashboard. |
| Documents | Save and read named local documents; duplicate titles fail safely instead of silently overwriting. |
| Email drafts | Create a stored draft; **nothing is sent**. |
| Calculator | Bounded arithmetic parser, never evaluating arbitrary Python. |
| Agent execution | Ordered plans, maximum eight tool steps, exact argument validation, individual approval, one-time tokens and event evidence. |
| Optional model planning | Operator-configured OpenAI-compatible Chat Completions server produces a structured plan; the same validation and approvals still apply. |

### Offline examples

One command per line. Supported commands are intentionally explicit so the demo is predictable without an AI provider.

```text
add task Prepare for a Google interview
remember I prefer English practice
list tasks
```

```text
recall English
calculate (8*12)+25
save document Job checklist | Resume, portfolio, and referral
read document Job checklist
draft email Recruiter follow-up | Hello, I am following up on my application.
list documents
remind 2027-01-01T09:00:00+05:30 | Review my applications
list reminders
complete task 1
ack reminder 1
```

Every state change pauses for human approval. For a new task or reminder, use the ID returned by execution. Results are never fabricated.

### Optional natural-language planning

If you have an existing compatible chat-completions provider or local LLM server, set these environment variables **locally** before launch:

- `BETABLU_MODEL_URL`: full chat-completions endpoint, e.g. a local provider's `http://127.0.0.1:8000/v1/chat/completions`
- `BETABLU_MODEL`: a model name supported by that provider
- `BETABLU_MODEL_KEY`: provider credential, only if required

The model only receives your request and the tool schema, not the workspace database or the user's provider key in prompt text. If configured for a remote service, the user request is transmitted to that service; do not include private information you do not want shared. The model must return a JSON tool plan. An invalid or unavailable planner fails safely before tool execution. A live model provider is optional and was not tested with a paid key; the planner interface was tested with a mock response.

## Architecture

```text
Browser dashboard (plain HTML / CSS / JS)
                  |
             JSON HTTP API
                  |
            Request validation
                  |
       Offline OR model-backed planner
                  |
       Strict tool allowlist + bounded plan
                  |
     Read-only tools | One-time human approval
                  |
          Atomic SQLite transaction
             |                 |
        Workspace state     Event log
        memory/tasks/       run history,
        reminders/docs      exact decisions/results
```

### Reliability design

- A planner cannot invent tools or add unexpected arguments.
- The approval token belongs to one immutable stored step, including exact arguments. Replays and concurrent duplicate approvals cannot repeat its write.
- Local writes, approval consumption, outcome, and audit event commit in the same SQLite transaction; a failed tool rolls back its own writes.
- Pending approvals and completed runs persist across restart.
- HTTP binds only to loopback. Host and Origin checks, cross-site rejection, CSRF token and Content Security Policy protect this single-user local app; content is rendered as text, not executable HTML.
- No secrets in repository. Workspace data is excluded by gitignore. The local database is private to the OS account but not encrypted.
- All model output is untrusted; no shell, arbitrary Python, or network/browser tool is exposed.

## Tests

```sh
python -m unittest discover -s tests -v
python -m compileall -q betablu
node --check betablu/static/app.js  # optional, if Node is installed
```

The automated suite covers plan validation, approvals/denials, persistence, exact token binding, replay/concurrent idempotency, tool argument bounds, failed operations, calendar timezones, arithmetic, local HTTP workflow and request protections. No paid API, external accounts or real email required.

## Product roadmap

The goal is not another chatbot. It is a dependable personal agent that can eventually use authorized tools and complete workflows safely.

1. **Current foundation:** local personal workspace, model-optional planning, approval and auditable execution.
2. **Next:** add per-user authentication, encrypted credentials, scoped connector interfaces and real data synchronization.
3. **Then:** real Gmail/calendar/GitHub integrations using OAuth with explicit permission, background job queue and delivery receipts.
4. **Later:** sandboxed coding and browser tools, explicit risk policies, verified execution and TraceGuard-style agent evaluation.
5. **Before production:** hosted security review, multi-user isolation, monitoring, recovery, load tests and actual provider and connector integration tests.

### Important limitations

This is a single-user working prototype, not a production-certified service or a clone of all Dot capabilities. No browser navigation, external web search, external messaging, GitHub writes, paid actions, computer control, cloud hosting, autonomous background wakes or long-term self-learning are implemented. Reminders are visible only in the dashboard while it is running. A model plans up to eight independent steps; it does not yet replan based on previous tool outputs. Do not expose the server to the internet. No original BetaBlu production data was migrated.

The previous BetaBlu prototype is preserved on the original branch and in Git history.
