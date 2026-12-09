"""Show that CartNest conversations survive a restart when sessions live in SQLite.

Usage:  uv run python persistence_demo.py
"""

import asyncio
from pathlib import Path

from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types

load_dotenv()

from cartnest_assistant.agent import root_agent  # noqa: E402  (needs env first)

DB_PATH = Path(__file__).parent / "cartnest_sessions.db"
APP = "cartnest_assistant"  # matches the agent folder, so `adk web` can open these sessions
USER = "cust-ada"  # in production: the id your login system authenticated


def new_runner() -> Runner:
    """What a fresh server process does at start-up."""
    return Runner(
        app_name=APP,
        agent=root_agent,
        session_service=SqliteSessionService(db_path=str(DB_PATH)),
    )


async def say(runner: Runner, session_id: str, text: str) -> None:
    print(f"\nYou:   {text}")
    message = types.Content(role="user", parts=[types.Part(text=text)])
    async for event in runner.run_async(
        user_id=USER, session_id=session_id, new_message=message
    ):
        for call in event.get_function_calls():
            print(f"  tool> {call.name}({dict(call.args)})")
        if event.is_final_response() and event.content and event.content.parts:
            print(f"Agent: {event.content.parts[0].text}")


async def show_state(runner: Runner, session_id: str) -> None:
    session = await runner.session_service.get_session(
        app_name=APP, user_id=USER, session_id=session_id
    )
    for key, value in sorted(session.state.items()):
        print(f"  state[{key!r}] = {value!r}")


async def main() -> None:
    DB_PATH.unlink(missing_ok=True)  # start every demo from an empty database

    print("=== Process 1: a new conversation ===")
    runner = new_runner()
    session = await runner.session_service.create_session(
        app_name=APP, user_id=USER
    )
    await say(
        runner,
        session.id,
        "Hi! The kettle from order CN-1001 arrived with a cracked lid. Can I return it?",
    )
    await say(runner, session.id, "SMS please.")
    await runner.close()
    del runner  # the server "restarts": nothing survives in memory

    print("\n=== Process 2: same database, same session id ===")
    runner = new_runner()
    await say(runner, session.id, "Sorry, what was my return number again?")
    await show_state(runner, session.id)

    print("\n=== Process 2: a brand-new session for the same customer ===")
    fresh = await runner.session_service.create_session(
        app_name=APP, user_id=USER
    )
    print(
        f"  new session {fresh.id[:8]}… starts with {len(fresh.events)} events and state:"
    )
    await show_state(runner, fresh.id)
    await say(
        runner,
        fresh.id,
        "I'd also like to return the mug set from CN-1001. It's just not my style.",
    )
    await runner.close()


if __name__ == "__main__":
    asyncio.run(main())
