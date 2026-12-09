"""Drive the SkyHaven assistant from plain Python, without the Dev UI.

Usage:  uv run python run_agent.py
"""

import asyncio

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

load_dotenv()

from skyhaven_assistant.agent import root_agent  # noqa: E402  (needs env first)

QUESTIONS = [
    "Is SH204 on time?",
    "What flights do you have from JFK to SFO today?",
]


async def main() -> None:
    runner = InMemoryRunner(agent=root_agent, app_name="skyhaven")
    session = await runner.session_service.create_session(
        app_name="skyhaven", user_id="customer-42"
    )

    for question in QUESTIONS:
        print(f"\nYou:   {question}")
        message = types.Content(role="user", parts=[types.Part(text=question)])
        async for event in runner.run_async(
            user_id="customer-42", session_id=session.id, new_message=message
        ):
            for call in event.get_function_calls():
                print(f"  tool> {call.name}({dict(call.args)})")
            if (
                event.is_final_response()
                and event.content
                and event.content.parts
            ):
                print(f"Agent: {event.content.parts[0].text}")


if __name__ == "__main__":
    asyncio.run(main())
