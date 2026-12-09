# Screenshot manifest

Every screenshot is a real capture of the code in this repository running
against Gemini (`gemini-3.5-flash`, ADK 2.16.0), taken on 2026-12-09 with
Playwright 1.55 (Chromium, 1440×900 viewport, device scale 2). Nothing is a
mock-up or placeholder. Re-capture with:

```bash
uv run --with playwright==1.55.0 python scripts/screenshots/partN.py
```

| File | Script | Shows | Used in |
| ---- | ------ | ----- | ------- |
| `part-1/01-dev-ui-chat.png` | `part1.py` | Dev UI conversation with `skyhaven_assistant`, tool calls inline | Part 1, figure 1 |
| `part-1/02-dev-ui-event-detail.png` | `part1.py` | Event inspector: the `get_flight_status` request and response | Part 1, figure 2 |
| `part-2/01-dev-ui-return-chat.png` | `part2.py` | CartNest return conversation; identity resolved from the session | Part 2, figure 1 |
| `part-2/02-dev-ui-state-tab.png` | `part2.py` | State tab with `user:`, `app:` and session-scoped keys | Part 2, figure 4 |
| `part-2/03-dev-ui-sqlite-session.png` | `part2.py` | A session created by `persistence_demo.py`, reopened from SQLite | Part 2, figure 5 |
| `part-3/01-desk-delegation.png` | `part3.py` | Coordinator delegating to three specialists; agent graph | Part 3, figure 3 |
| `part-3/02-workflow-paused.png` | `part3.py` | Re-accommodation workflow paused on `RequestInput` with numbered options | Part 3, figure 1 |
| `part-3/03-workflow-complete.png` | `part3.py` | The workflow resumed and the booking moved | Part 3, figure 4 |
| `part-4/01-approval-requested.png` | `part4.py` | “Allow issue_refund?” confirmation dialog for a $300 refund | Part 4, figure 1 |
| `part-4/02-approved-refund.png` | `part4.py` | The approved refund completing via `finish_task` | Part 4, figure 3 |
| `part-4/03-attacks-blocked.png` | `part4.py` | Prompt injection refused; another customer's booking not found | Part 4, figure 4 |
| `part-5/01-container-dev-ui.png` | `part5.py` | Dev UI served by the `adk deploy docker` container | repository only |
| `part-5/02-jaeger-trace.png` | `part5.py` | One request traced over OTLP into Jaeger: 6.41 s, 15 spans | Part 5, figure 2 |

`part-5/02-jaeger-trace.png` was captured at 1600×1000 and cropped to the trace
(3200×1360) to remove empty space below it. Part 5 needs the container and
Jaeger running first; see `part-5-production/README.md`.

Verbatim terminal output quoted in the articles is in `docs/transcripts/`.
