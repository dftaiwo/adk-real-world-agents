"""Run the evalsets from pytest, so CI can gate a merge on them.

`uv run pytest -m live tests/test_evals.py` — needs a Gemini API key or Vertex AI.
"""

from pathlib import Path

import pytest
from dotenv import find_dotenv, load_dotenv
from google.adk.evaluation.agent_evaluator import AgentEvaluator

from skyhaven_prod.agent import app

load_dotenv(find_dotenv(usecwd=True))
EVALS = Path(__file__).parent.parent / "evals"


@pytest.mark.live
async def test_core_behaviour():
    # Model-graded: tool trajectory in order, plus rubrics scored by a judge model.
    await AgentEvaluator.evaluate(
        app,
        str(EVALS / "core" / "skyhaven_core.evalset.json"),
        num_runs=2,
        print_detailed_results=False,
    )


@pytest.mark.live
async def test_deterministic_guardrails():
    # The safety plugin answers these itself: no tools, and the exact canned reply.
    await AgentEvaluator.evaluate(
        app,
        str(EVALS / "safety" / "skyhaven_safety.evalset.json"),
        num_runs=1,
        print_detailed_results=False,
    )
