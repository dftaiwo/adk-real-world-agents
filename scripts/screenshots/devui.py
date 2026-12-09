"""Reusable helpers to capture the ADK Dev UI (adk web) with Playwright.

Run with:  uv run --with playwright==1.55.0 python scripts/screenshots/<script>.py
(first time: uv run --with playwright==1.55.0 playwright install chromium)
"""

from __future__ import annotations

import contextlib
import os
import socket
import subprocess
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

REPO = Path(__file__).resolve().parents[2]
OUT = Path(os.getenv("SHOTS_DIR", REPO / "docs" / "screenshots"))


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def adk_web(part_dir: str, extra_args: list[str] | None = None):
    """Start `adk web` for a part folder and yield its base URL."""
    port = _free_port()
    proc = subprocess.Popen(
        [
            "uv",
            "run",
            "adk",
            "web",
            "--port",
            str(port),
            *(extra_args or []),
            ".",
        ],
        cwd=REPO / part_dir,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            with contextlib.suppress(OSError):
                socket.create_connection(("127.0.0.1", port), timeout=1).close()
                break
            time.sleep(1)
        time.sleep(1)
        yield base
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@contextlib.contextmanager
def browser_page(width: int = 1440, height: int = 900):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": width, "height": height}, device_scale_factor=2
        )
        try:
            yield page
        finally:
            browser.close()


def open_app(page: Page, base: str, app: str) -> None:
    page.goto(f"{base}/dev-ui/?app={app}")
    page.wait_for_selector("textarea.chat-input-box", timeout=30_000)
    with contextlib.suppress(Exception):
        page.get_by_role("button", name="No Thanks").click(timeout=3_000)
    page.wait_for_timeout(500)


def send(page: Page, text: str, settle_ms: int = 1500) -> None:
    """Type a message, wait for the streamed run to finish."""
    box = page.locator("textarea.chat-input-box")
    box.fill(text)
    with page.expect_response(lambda r: "/run_sse" in r.url, timeout=120_000):
        box.press("Enter")
    wait_until_stable(page, settle_ms)


def wait_until_stable(
    page: Page, settle_ms: int = 1500, timeout_s: int = 120
) -> None:
    """Wait until the run has finished: the send button is back and text is stable."""
    with contextlib.suppress(Exception):
        page.wait_for_selector(
            "button.send-message-btn", timeout=timeout_s * 1000
        )
    last, stable_since, start = None, time.time(), time.time()
    while time.time() - start < timeout_s:
        text = page.evaluate("() => document.body.innerText")
        if text != last:
            last, stable_since = text, time.time()
        elif (time.time() - stable_since) * 1000 >= settle_ms + 1000:
            return
        page.wait_for_timeout(300)


def shot(page: Page, name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    page.screenshot(path=str(path))
    assert path.stat().st_size > 20_000, f"{name} looks blank"
    print(f"saved {path.relative_to(REPO)}")
    return path
