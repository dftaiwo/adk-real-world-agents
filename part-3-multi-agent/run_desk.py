"""Talk to the SkyHaven coordinator and watch it delegate to specialists.

Usage:  uv run python run_desk.py
"""

import asyncio

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

load_dotenv()

from skyhaven_desk.agent import app  # noqa: E402

CONVERSATION = [
    "Is SH204 still delayed?",
    "How many checked bags can I take in economy?",
    "My flight got cancelled, can you move me to another one? Booking SKY7Q2.",
    "The 19:45 one, please.",
]


async def main() -> None:
    runner = InMemoryRunner(app=app)
    session = await runner.session_service.create_session(
        app_name="skyhaven_desk", user_id="user"
    )
    for text in CONVERSATION:
        print(f"\nYou: {text}")
        message = types.Content(role="user", parts=[types.Part(text=text)])
        async for event in runner.run_async(
            user_id="user", session_id=session.id, new_message=message
        ):
            for call in event.get_function_calls():
                print(
                    f"  [{event.author}] calls {call.name}({dict(call.args or {})})"
                )
            if (
                event.content
                and event.content.parts
                and event.content.parts[0].text
            ):
                if event.author != "user" and not event.partial:
                    print(
                        f"  [{event.author}] {event.content.parts[0].text.strip()}"
                    )


if __name__ == "__main__":
    asyncio.run(main())
