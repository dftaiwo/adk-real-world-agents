"""Live tests: call Gemini. Run with `uv run pytest -m live`."""

import pytest
from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

from skyhaven_desk.agent import app
from skyhaven_reaccommodation.agent import root_agent as workflow

load_dotenv()


def text(message: str) -> types.Content:
    return types.Content(role="user", parts=[types.Part(text=message)])


async def run_turn(runner, session_id, message):
    calls, texts, interrupt = [], [], None
    async for event in runner.run_async(
        user_id="user", session_id=session_id, new_message=message
    ):
        for call in event.get_function_calls():
            calls.append((event.author, call.name))
            if call.name == "adk_request_input":
                interrupt = call.id
        if (
            event.content
            and event.content.parts
            and event.content.parts[0].text
        ):
            texts.append(event.content.parts[0].text)
    return calls, " ".join(texts), interrupt


@pytest.mark.live
async def test_coordinator_delegates_baggage_question():
    runner = InMemoryRunner(app=app)
    session = await runner.session_service.create_session(
        app_name=app.name, user_id="user"
    )
    calls, answer, _ = await run_turn(
        runner,
        session.id,
        text("What is the business class baggage allowance?"),
    )
    assert ("skyhaven_desk", "baggage_agent") in calls
    assert ("baggage_agent", "get_baggage_allowance") in calls
    assert "32" in answer


@pytest.mark.live
async def test_workflow_pauses_then_rebooks_the_chosen_option():
    runner = InMemoryRunner(agent=workflow, app_name="wf")
    session = await runner.session_service.create_session(
        app_name="wf", user_id="user"
    )
    _, offer, interrupt = await run_turn(
        runner, session.id, text("Booking SKY7Q2 was cancelled")
    )
    assert interrupt is not None
    assert "AU882" in offer and "SH519" in offer
    reply = types.Content(
        role="user",
        parts=[
            types.Part(
                function_response=types.FunctionResponse(
                    id=interrupt,
                    name="adk_request_input",
                    response={"result": "1"},
                )
            )
        ],
    )
    _, done, _ = await run_turn(runner, session.id, reply)
    assert "AU882" in done
