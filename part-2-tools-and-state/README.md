# Part 2 — Tools, state and sessions

A CartNest (fictional online store) order assistant that resolves the customer
from the session, keeps state in four scopes, starts validated returns, emits a
typed ticket with `output_schema`, and persists sessions in SQLite.

All data is synthetic. Run everything from this folder; the `.env` at the repo
root is picked up automatically.

```bash
cd part-2-tools-and-state

uv run adk web .                       # Dev UI; user id "user" maps to demo customer cust-ada
uv run python persistence_demo.py      # restart-proof sessions + user: state across sessions
uv run python ticket_demo.py           # structured output: a ReturnTicket as JSON

# Open the persistence demo's sessions in the Dev UI:
uv run adk web --session_service_uri sqlite:///./cartnest_sessions.db .
# then visit http://127.0.0.1:8000/dev-ui/?app=cartnest_assistant&userId=cust-ada

uv run pytest -q                       # offline tests (no model calls)
uv run pytest -q -m live               # live tests (call Gemini)
```

Layout:

```text
cartnest_assistant/
├── agent.py        # root_agent: instruction with {state} templates + callback
├── tools.py        # context-aware tools; identity from tool_context.user_id
├── store_data.py   # synthetic customers, orders and returns
└── ticket.py       # ReturnTicket schema + ticket_agent (output_schema)
persistence_demo.py # SqliteSessionService across a simulated restart
ticket_demo.py      # chat -> transcript -> typed ticket
tests/              # offline tool tests + live behaviour tests
```

Note: by default `adk web` in ADK 2.16 already stores sessions in
`cartnest_assistant/.adk/session.db`, so `user:` state survives a Dev UI
restart. Delete that file to start over.
