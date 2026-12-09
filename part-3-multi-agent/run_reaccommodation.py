"""Run the re-accommodation Workflow end to end, including the human pause.

Usage:  uv run python run_reaccommodation.py
"""

import asyncio

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

load_dotenv()

from skyhaven_reaccommodation.agent import root_agent  # noqa: E402

APP, USER = "skyhaven_reaccommodation", "user"


async def send(runner, session_id, message: types.Content) -> str | None:
    """Stream one turn; return the interrupt id if the workflow paused for input."""
    interrupt_id = None
    async for event in runner.run_async(
        user_id=USER, session_id=session_id, new_message=message
    ):
        if event.node_info and event.node_info.path and event.actions.route:
            node = event.node_info.path.split("/")[-1].split("@")[0]
            print(f"  [{node}] route -> {event.actions.route}")
        for call in event.get_function_calls():
            if call.name == "adk_request_input":
                interrupt_id = call.id
                print(f"  [paused] {call.args['message']}")
        if (
            event.content
            and event.content.parts
            and event.content.parts[0].text
        ):
            print(f"  [{event.author}] {event.content.parts[0].text.strip()}")
    return interrupt_id


async def main() -> None:
    runner = InMemoryRunner(agent=root_agent, app_name=APP)
    session = await runner.session_service.create_session(
        app_name=APP, user_id=USER
    )

    print("Customer: My flight was cancelled. Booking SKY7Q2.")
    first = types.Content(
        role="user",
        parts=[types.Part(text="My flight was cancelled. Booking SKY7Q2.")],
    )
    interrupt_id = await send(runner, session.id, first)

    # The customer's reply resumes the paused node: it is a function response
    # to adk_request_input, not a new text message (which would start over).
    print("\nCustomer: the second one please")
    reply = types.Content(
        role="user",
        parts=[
            types.Part(
                function_response=types.FunctionResponse(
                    id=interrupt_id,
                    name="adk_request_input",
                    response={"result": "the second one please"},
                )
            )
        ],
    )
    await send(runner, session.id, reply)


if __name__ == "__main__":
    asyncio.run(main())
