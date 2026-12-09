"""Part 2 screenshots: returns chat, the State tab, and a SQLite session reopened in the Dev UI."""

import sqlite3
import subprocess

from devui import REPO, adk_web, browser_page, open_app, send, shot

PART = REPO / "part-2-tools-and-state"

# adk web keeps sessions (and user: state) in <agent>/.adk/session.db by default.
# Start from a clean slate so the agent has no remembered contact preference.
(PART / "cartnest_assistant" / ".adk" / "session.db").unlink(missing_ok=True)

with adk_web("part-2-tools-and-state") as base, browser_page() as page:
    open_app(page, base, "cartnest_assistant")
    send(
        page,
        "Hi! The kettle from order CN-1001 arrived with a cracked lid. Can I return it?",
    )
    send(page, "SMS please.")
    shot(page, "part-2/01-dev-ui-return-chat.png")
    page.get_by_role("tab", name="State").click()
    page.wait_for_timeout(1500)
    shot(page, "part-2/02-dev-ui-state-tab.png")

# Re-create the persistence demo's database, then open its first session in the Dev UI.
demo = subprocess.run(
    ["uv", "run", "python", "persistence_demo.py"],
    cwd=PART,
    check=True,
    capture_output=True,
    text=True,
)
(
    REPO / "docs" / "screenshots" / "part-2" / "persistence-demo-output.txt"
).write_text(demo.stdout)
with sqlite3.connect(PART / "cartnest_sessions.db") as db:
    (session_id,) = db.execute(
        "SELECT id FROM sessions ORDER BY create_time LIMIT 1"
    ).fetchone()

with (
    adk_web(
        "part-2-tools-and-state",
        ["--session_service_uri", "sqlite:///./cartnest_sessions.db"],
    ) as base,
    browser_page() as page,
):
    page.goto(
        f"{base}/dev-ui/?app=cartnest_assistant&userId=cust-ada&session={session_id}"
    )
    page.wait_for_selector("textarea.chat-input-box", timeout=30_000)
    try:
        page.get_by_role("button", name="No Thanks").click(timeout=3_000)
    except Exception:
        pass
    page.get_by_text("what was my return number again").first.wait_for(
        timeout=30_000
    )
    page.wait_for_timeout(1500)
    page.get_by_role("tab", name="State").click()
    page.wait_for_timeout(1500)
    shot(page, "part-2/03-dev-ui-sqlite-session.png")
