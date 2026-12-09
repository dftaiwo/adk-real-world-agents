"""Live: an approval can arrive at a different instance than the request.

On Cloud Run, the request that triggers an approval and the approval itself may
land on different instances. With a shared session store that must still work.
The ADK docs list tool confirmation as unsupported with DatabaseSessionService;
this test pins the behaviour of the version we actually run (2.16.0).
"""

import pytest
from dotenv import find_dotenv, load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.genai import types

from skyhaven_prod import data
from skyhaven_prod.agent import app

load_dotenv(find_dotenv(usecwd=True))


@pytest.mark.live
async def test_refund_approval_resumes_on_a_fresh_instance(tmp_path):
    db = f"sqlite+aiosqlite:///{tmp_path / 'sessions.db'}"

    instance_a = Runner(app=app, session_service=DatabaseSessionService(db))
    session = await instance_a.session_service.create_session(
        app_name=app.name, user_id="user"
    )
    ask = types.Content(
        role="user",
        parts=[
            types.Part(
                text="SH318 was cancelled. Refund $300 on booking SKY7Q2."
            )
        ],
    )
    confirmation_id = None
    async for event in instance_a.run_async(
        user_id="user", session_id=session.id, new_message=ask
    ):
        for call in event.get_function_calls():
            if call.name == "adk_request_confirmation":
                confirmation_id = call.id
    assert confirmation_id and data.REFUNDS == []

    instance_b = Runner(app=app, session_service=DatabaseSessionService(db))
    approve = types.Content(
        role="user",
        parts=[
            types.Part(
                function_response=types.FunctionResponse(
                    id=confirmation_id,
                    name="adk_request_confirmation",
                    response={"confirmed": True},
                )
            )
        ],
    )
    async for _ in instance_b.run_async(
        user_id="user", session_id=session.id, new_message=approve
    ):
        pass
    assert [r["amount"] for r in data.REFUNDS] == [300]
