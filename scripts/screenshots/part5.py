"""Part 5 screenshots, taken against the container started by `adk deploy docker`
with OTLP export to a local Jaeger (see part-5-production/README.md):

    uv run --with playwright==1.55.0 python scripts/screenshots/part5.py
"""

import json
import os
import time
import urllib.request

from devui import browser_page, open_app, send, shot

AGENT = os.environ.get("SKYHAVEN_URL", "http://localhost:8080")
JAEGER = os.environ.get("JAEGER_URL", "http://localhost:16686")

# 1. The production image still serves the Dev UI when deployed --with_ui.
with browser_page() as page:
    open_app(page, AGENT, "skyhaven_prod")
    send(page, "My flight SH318 was cancelled. Booking SKY7Q2. What are my options to get to SFO?")
    shot(page, "part-5/01-container-dev-ui.png")

# 2. The trace for that request, exported over OTLP and opened in Jaeger.
# Spans are batched before export, so give the exporter a few seconds.
for _ in range(30):
    with urllib.request.urlopen(f"{JAEGER}/api/traces?service=skyhaven-prod&operation=POST%20/run_sse&limit=1") as r:
        traces = json.load(r)["data"]
    if traces:
        break
    time.sleep(1)
trace_id = traces[0]["traceID"]
with browser_page(1600, 1000) as page:
    page.goto(f"{JAEGER}/trace/{trace_id}")
    page.get_by_text("invoke_agent rebooking_agent").first.wait_for(timeout=30_000)
    page.wait_for_timeout(1500)
    shot(page, "part-5/02-jaeger-trace.png")
