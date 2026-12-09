#!/usr/bin/env bash
# Deploy the guarded SkyHaven desk to Cloud Run as a PRIVATE service.
#
#   PROJECT=my-project ./deploy.sh
#
# Requirements: billing enabled on the project; Cloud Run, Cloud Build,
# Artifact Registry, Vertex AI, Cloud Trace and Cloud Logging APIs enabled.
# The service calls Gemini on Vertex AI as its service account: no API key ships.
set -euo pipefail

: "${PROJECT:?Set PROJECT to your Google Cloud project id}"
REGION="${REGION:-us-central1}"
SERVICE="${SERVICE:-skyhaven-desk}"
SA="skyhaven-agent@${PROJECT}.iam.gserviceaccount.com"

# 1. A dedicated, least-privilege identity for the agent.
gcloud iam service-accounts describe "$SA" --project "$PROJECT" >/dev/null 2>&1 ||
  gcloud iam service-accounts create skyhaven-agent --project "$PROJECT" \
    --display-name "SkyHaven desk agent"
for role in roles/aiplatform.user roles/cloudtrace.agent roles/logging.logWriter roles/monitoring.metricWriter; do
  gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:$SA" \
    --role "$role" --condition None --quiet >/dev/null
done

# 2. Build and deploy. Everything after `--` is passed to `gcloud run deploy`.
uv run adk deploy cloud_run \
  --project "$PROJECT" \
  --region "$REGION" \
  --service_name "$SERVICE" \
  --otel_to_cloud \
  --env GOOGLE_CLOUD_LOCATION=global \
  --env SKYHAVEN_REFUND_APPROVAL_THRESHOLD=150 \
  --env SKYHAVEN_REFUND_HARD_LIMIT=1000 \
  --env SKYHAVEN_POLICY_VERSION=2026-12-01 \
  ${SESSION_SERVICE_URI:+--session_service_uri "$SESSION_SERVICE_URI"} \
  skyhaven_prod \
  -- \
  --no-allow-unauthenticated \
  --service-account "$SA" \
  --min-instances 0 \
  --max-instances "${MAX_INSTANCES:-1}" \
  --labels app=skyhaven-desk,series=adk-real-world-agents
