"""Live smoke test: really calls Gemini. Run with `uv run pytest -m live`."""

import pytest
from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

from skyhaven_assistant.agent import root_agent

load_dotenv()


@pytest.mark.live
async def test_agent_uses_status_tool_for_delayed_flight():
    runner = InMemoryRunner(agent=root_agent, app_name="skyhaven")
    session = await runner.session_service.create_session(
        app_name="skyhaven", user_id="t"
    )
    calls, final = [], ""
    async for event in runner.run_async(
        user_id="t",
        session_id=session.id,
        new_message=types.Content(
            role="user", parts=[types.Part(text="Is SH204 on time?")]
        ),
    ):
        calls += [c.name for c in event.get_function_calls()]
        if event.is_final_response() and event.content and event.content.parts:
            final = event.content.parts[0].text or ""
    assert calls == ["get_flight_status"]
    assert "14:35" in final
