"""Part 1 screenshots: Dev UI chat + event inspection."""

from devui import adk_web, browser_page, open_app, send, shot

with adk_web("part-1-first-agent") as base, browser_page() as page:
    open_app(page, base, "skyhaven_assistant")
    send(page, "Hi! Is flight SH204 on time?")
    send(page, "What other flights do you have from JFK to SFO today?")
    shot(page, "part-1/01-dev-ui-chat.png")
    page.get_by_text('get_flight_status("SH204")').first.click()
    page.wait_for_timeout(1200)
    shot(page, "part-1/02-dev-ui-event-detail.png")
