"""Turn a returns conversation into a typed ReturnTicket with output_schema.

Usage:  uv run python ticket_demo.py
"""

import asyncio
import json

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

load_dotenv()

from cartnest_assistant.agent import root_agent  # noqa: E402  (needs env first)
from cartnest_assistant.ticket import ReturnTicket, ticket_agent  # noqa: E402

USER = "cust-ada"


async def ask(runner, session_id: str, text: str) -> None:
    message = types.Content(role="user", parts=[types.Part(text=text)])
    async for _ in runner.run_async(
        user_id=USER, session_id=session_id, new_message=message
    ):
        pass


def transcript(session) -> str:
    """What the customer and assistant said, plus the facts the tools returned."""
    lines = []
    for event in session.events:
        for part in event.content.parts if event.content else []:
            if part.text:
                lines.append(f"{event.author}: {part.text.strip()}")
            elif part.function_response:
                result = part.function_response.response
                lines.append(
                    f"[tool {part.function_response.name}] {json.dumps(result)}"
                )
    return "\n".join(lines)


async def write_ticket(conversation: str) -> ReturnTicket:
    runner = InMemoryRunner(agent=ticket_agent, app_name="cartnest_tickets")
    session = await runner.session_service.create_session(
        app_name="cartnest_tickets", user_id="backend"
    )
    message = types.Content(role="user", parts=[types.Part(text=conversation)])
    async for _ in runner.run_async(
        user_id="backend", session_id=session.id, new_message=message
    ):
        pass
    session = await runner.session_service.get_session(
        app_name="cartnest_tickets", user_id="backend", session_id=session.id
    )
    return ReturnTicket.model_validate(session.state["return_ticket"])


async def main() -> None:
    chat = InMemoryRunner(agent=root_agent, app_name="cartnest_assistant")
    session = await chat.session_service.create_session(
        app_name="cartnest_assistant", user_id=USER
    )
    await ask(
        chat,
        session.id,
        "My kettle from CN-1001 arrived with a cracked lid. I'd like to return it.",
    )
    await ask(
        chat,
        session.id,
        "Email is fine. Honestly a bit annoyed, it was a gift.",
    )
    session = await chat.session_service.get_session(
        app_name="cartnest_assistant", user_id=USER, session_id=session.id
    )

    conversation = transcript(session)
    print(conversation, end="\n\n")
    ticket = await write_ticket(conversation)
    print(ticket.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
