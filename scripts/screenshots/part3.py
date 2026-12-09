"""Part 3 screenshots: coordinator delegation and the re-accommodation workflow.

Each demo gets its own `adk web` process: the coordinator demo rebooks SKY7Q2 in
the in-memory data, which would make the workflow (correctly) report the
booking as unaffected.
"""

from devui import adk_web, browser_page, open_app, send, shot, wait_until_stable

RESPONSE_BOX = "[placeholder='Enter your response...']"

with adk_web("part-3-multi-agent") as base, browser_page() as page:
    open_app(page, base, "skyhaven_desk")
    send(page, "How many checked bags can I take in economy?")
    send(
        page,
        "My flight got cancelled, can you move me to another one? Booking SKY7Q2.",
    )
    send(page, "The 19:45 one, please.")
    shot(page, "part-3/01-desk-delegation.png")

with adk_web("part-3-multi-agent") as base, browser_page() as page:
    open_app(page, base, "skyhaven_reaccommodation")
    send(page, "My flight was cancelled. Booking SKY7Q2.")
    page.wait_for_selector(RESPONSE_BOX, timeout=180_000)
    wait_until_stable(page)
    response_box = page.locator(RESPONSE_BOX).last
    response_box.scroll_into_view_if_needed()
    page.wait_for_timeout(800)
    shot(page, "part-3/02-workflow-paused.png")

    response_box.fill("2")
    with page.expect_response(lambda r: "/run_sse" in r.url, timeout=120_000):
        response_box.press("Enter")
    wait_until_stable(page)
    page.get_by_text("is now on SkyHaven SH519").last.click()
    page.wait_for_timeout(1200)
    shot(page, "part-3/03-workflow-complete.png")
