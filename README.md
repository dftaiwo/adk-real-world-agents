# ADK in the real world

Companion code for a five-part series on building production-grade agents with
[Google's Agent Development Kit (ADK)](https://adk.dev) 2.16, using two realistic
scenarios: **SkyHaven Airways**, an airline customer desk, and **CartNest**, an
online store's order assistant. Both brands, and all their data, are fictional.

| Part | Folder | What you build |
| ---- | ------ | -------------- |
| 1. Your first ADK agent | [`part-1-first-agent`](part-1-first-agent) | A flight-status agent with two tools; the Dev UI; your first tests |
| 2. Tools, state and sessions | [`part-2-tools-and-state`](part-2-tools-and-state) | A CartNest order assistant: identity from the session, state scopes, structured output, SQLite sessions |
| 3. Multi-agent systems and workflows | [`part-3-multi-agent`](part-3-multi-agent) | A coordinator with specialist sub-agents, and a graph workflow with parallel search and a human-in-the-loop pause |
| 4. Guardrails and human-in-the-loop | [`part-4-guardrails`](part-4-guardrails) | Six layers of defence: a safety plugin, policy callbacks, tool confirmation and an audit trail |
| 5. Evaluation, tracing and Cloud Run | [`part-5-production`](part-5-production) | Evalsets and a CI gate, OpenTelemetry traces, JSON audit logs and a private Cloud Run deployment |

## Quick start

You need Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/dftaiwo/adk-real-world-agents.git
cd adk-real-world-agents
uv sync
cp .env.example .env          # then add a Gemini API key from https://aistudio.google.com/apikey

cd part-1-first-agent
uv run adk web .              # open http://127.0.0.1:8000
```

Every part runs from its own folder and reads the `.env` at the repository root.

## Tests

Each part has offline tests (no model calls, no key needed) and live tests that
call Gemini.

```bash
cd part-3-multi-agent
uv run pytest -q              # offline
uv run pytest -q -m live      # live
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs the offline
tests of every part on each pull request, and the Part 5 evalsets when a
`GOOGLE_API_KEY` repository secret is configured.

## Repository layout

```text
part-*/                 one folder per article, each independently runnable
docs/screenshots/       the screenshots used in the articles (see MANIFEST.md)
docs/transcripts/       verbatim output of the runs quoted in the articles
scripts/screenshots/    Playwright scripts that re-capture every screenshot
```

## Versions

`google-adk[db,eval]==2.16.0`, Python 3.12, model `gemini-3.5-flash`
(override with `ADK_MODEL` in `.env`). Exact versions are pinned in `uv.lock`.

## Licence

Apache License 2.0 (see `LICENSE`), the same licence as ADK itself.
Copyright 2026 Femi TAIWO. The airline and shop in the examples are fictional.
