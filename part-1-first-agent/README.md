# Part 1 — Your first ADK agent

A SkyHaven Airways (fictional) flight-status agent with two tools:
`get_flight_status` and `find_flights`. All data is synthetic.

```bash
cd part-1-first-agent

uv run adk web .              # Dev UI at http://127.0.0.1:8000
uv run adk run skyhaven_assistant   # chat in the terminal
uv run python run_agent.py    # the agent driven from Python with InMemoryRunner

uv run pytest -q              # offline tests (no model calls)
uv run pytest -q -m live      # live test (calls Gemini)
```

Layout:

```text
skyhaven_assistant/
├── agent.py         # tools and root_agent
└── flight_data.py   # synthetic flights
run_agent.py         # programmatic runner
tests/               # tool tests and one live test
```
