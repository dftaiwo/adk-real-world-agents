# Part 5 — Evaluation, tracing and Cloud Run

The guarded SkyHaven desk from Part 4, made ready to run in production:
golden evalsets gated in CI, OpenTelemetry traces, structured audit logs for
Cloud Logging, limits in configuration, and a private Cloud Run deployment.

All data is synthetic. Run everything from this folder; the `.env` at the repo
root is picked up automatically.

```bash
cd part-5-production

uv run pytest -q                                   # offline tests (no model calls)
uv run pytest -q -m live                           # evalsets + live checks (call Gemini)

# Evalsets from the CLI
uv run adk eval skyhaven_prod evals/core/skyhaven_core.evalset.json \
  --config_file_path evals/core/test_config.json --print_detailed_results
uv run adk eval skyhaven_prod evals/safety/skyhaven_safety.evalset.json \
  --config_file_path evals/safety/test_config.json
```

## Rehearse the deployment locally

`adk deploy docker` builds the same image `adk deploy cloud_run` builds.

```bash
docker run -d --name jaeger -p 16686:16686 -p 4318:4318 jaegertracing/jaeger:2.11.0

uv run adk deploy docker --with_ui --port 8080 --service_name skyhaven-prod \
  --env OTEL_EXPORTER_OTLP_ENDPOINT=http://host.docker.internal:4318 \
  --env OTEL_SERVICE_NAME=skyhaven-prod \
  --provider-args="--env-file=$(cd .. && pwd)/.env" \
  skyhaven_prod

open http://localhost:8080/dev-ui/       # the agent
open http://localhost:16686              # its traces
```

## Deploy to Cloud Run (private)

```bash
PROJECT=my-project ./deploy.sh
gcloud run services proxy skyhaven-desk --project my-project --region us-central1 --port 8080
# ...test at http://localhost:8080, then clean up:
gcloud run services delete skyhaven-desk --project my-project --region us-central1
```

The service is deployed with `--no-allow-unauthenticated`, runs as its own
service account, and calls Gemini on Vertex AI — no API key is shipped. Sessions
default to in-memory, so `deploy.sh` caps the service at one instance; set
`SESSION_SERVICE_URI` (for example a Cloud SQL `postgresql+asyncpg://` URL) to
scale out.

Layout:

```text
skyhaven_prod/
├── agent.py           # the Part 4 desk, plus JSON logging
├── config.py          # refund limits and policy version from the environment
├── logging_setup.py   # audit log as JSON lines for Cloud Logging
├── plugin.py          # safety plugin (input screening, identity, audit, redaction)
├── policies.py        # business rules and the approval threshold
├── requirements.txt   # extra packages for the image (OTLP exporter)
└── .gcloudignore      # keeps .env and caches out of the image
evals/
├── core/              # model-graded: trajectory (IN_ORDER) + rubric judge
└── safety/            # deterministic: no tools (EXACT) + exact canned reply
tests/
├── test_guardrails.py, test_production.py      # offline
└── test_evals.py, test_live_production.py      # live
```
