# Part 3 — Multi-agent systems and workflows

Two ways to orchestrate the SkyHaven (fictional airline) desk. All data is synthetic.

- `skyhaven_desk` — a coordinator delegating to three specialists:
  `flight_status_agent` and `baggage_agent` (`single_turn`) and
  `rebooking_agent` (`task`).
- `skyhaven_reaccommodation` — a graph `Workflow` that re-accommodates a passenger
  on a cancelled flight: route in code, search SkyHaven and partner flights in
  parallel, apply the rebooking policy, let a model write the offer, pause for
  the customer's choice with `RequestInput`, then rebook.

```bash
cd part-3-multi-agent

uv run adk web .                        # both apps in the Dev UI
uv run python run_desk.py               # a four-turn conversation with the desk
uv run python run_reaccommodation.py    # the workflow, including pause and resume

uv run pytest -q                        # offline tests, including graph routing
uv run pytest -q -m live                # live tests (call Gemini)
```
