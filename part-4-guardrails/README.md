# Part 4 — Guardrails and human-in-the-loop

The Part 3 desk hardened for customers (SkyHaven is fictional; all data is synthetic):

| Layer | Where | Stops |
| ----- | ----- | ----- |
| Input screening | `plugin.py` · `before_model_callback` | prompt-injection phrasing, card numbers |
| Instructions | `agent.py` | out-of-scope requests (soft layer) |
| Identity | `plugin.py` · `before_tool_callback` | touching another customer's booking or bag |
| Business policy | `policies.py` · agent `before_tool_callback` | free changes on on-time flights, refunds above the fare |
| Human approval | `FunctionTool(require_confirmation=...)` | rebooking without consent, refunds above $150 |
| Audit and redaction | `plugin.py` · `after_tool` / `after_model` | unlogged writes, card numbers in replies |

```bash
cd part-4-guardrails

uv run adk web .                   # try the Approve / Reject dialog
uv run python run_guardrails.py    # five attack and approval scenarios, with audit lines

uv run pytest -q                   # offline tests
uv run pytest -q -m live           # live tests (call Gemini)
```
