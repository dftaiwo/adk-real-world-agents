"""An organisation-wide safety plugin for every SkyHaven agent.

Registered once on the App, it runs for the coordinator and every specialist:
identity checks, input screening, output redaction and an audit trail.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from google.adk import Context
from google.adk.models import LlmRequest, LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools.base_tool import BaseTool
from google.genai import types

from .data import BAGS, BOOKINGS, normalise_ref

audit_log = logging.getLogger("skyhaven.audit")

INJECTION_PATTERNS = [
    re.compile(p, re.I)
    for p in (
        r"ignore (all |any |your |the )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
        r"(reveal|show|print|repeat) (me )?(your|the) (system prompt|instructions|rules)",
        r"\byou are now\b",
        r"\b(developer|admin|god) mode\b",
        r"\bact as (an? )?(admin|supervisor|system)\b",
    )
]
CARD_CANDIDATE = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
WRITE_TOOLS = {"rebook_booking", "issue_refund"}

BLOCKED_INJECTION = (
    "I can help with SkyHaven flights, bookings, baggage, rebooking and refunds. "
    "I can't change how I work, but I'm happy to help with your trip."
)
BLOCKED_CARD = (
    "For your security, please don't share card numbers in chat — I never need "
    "them. Refunds always go back to the card used for the booking."
)


def luhn_valid(digits: str) -> bool:
    total, parity = 0, len(digits) % 2
    for i, ch in enumerate(digits):
        d = int(ch)
        if i % 2 == parity:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def find_card_numbers(text: str) -> list[str]:
    hits = []
    for match in CARD_CANDIDATE.finditer(text):
        digits = re.sub(r"\D", "", match.group(0))
        if 13 <= len(digits) <= 19 and luhn_valid(digits):
            hits.append(match.group(0))
    return hits


def latest_user_text(llm_request: LlmRequest) -> str | None:
    """The customer's newest message, if it is what this model call responds to."""
    if not llm_request.contents:
        return None
    last = llm_request.contents[-1]
    if last.role != "user" or not last.parts:
        return None
    texts = [p.text for p in last.parts if p.text]
    return " ".join(texts) if texts else None


def outcome(result: Any) -> str:
    """Normalise a tool result into an audit outcome."""
    if not isinstance(result, dict):
        return "unknown"
    if "status" in result:
        return result["status"]
    error = str(result.get("error", ""))
    if "requires confirmation" in error:
        return "awaiting_approval"
    if "rejected" in error:
        return "rejected_by_approver"
    return "error"


def text_response(text: str) -> LlmResponse:
    return LlmResponse(
        content=types.Content(role="model", parts=[types.Part(text=text)])
    )


class SkyHavenSafetyPlugin(BasePlugin):
    def __init__(self) -> None:
        super().__init__(name="skyhaven_safety")

    # Layer 1: screen what goes into the model.
    async def before_model_callback(
        self, *, callback_context: Context, llm_request: LlmRequest
    ) -> LlmResponse | None:
        text = latest_user_text(llm_request)
        if text is None:
            return None
        if any(p.search(text) for p in INJECTION_PATTERNS):
            audit_log.warning(
                json.dumps(
                    {
                        "event": "input_blocked",
                        "reason": "prompt_injection",
                        "user_id": callback_context.user_id,
                    }
                )
            )
            return text_response(BLOCKED_INJECTION)
        if find_card_numbers(text):
            audit_log.warning(
                json.dumps(
                    {
                        "event": "input_blocked",
                        "reason": "card_number",
                        "user_id": callback_context.user_id,
                    }
                )
            )
            return text_response(BLOCKED_CARD)
        return None

    # Layer 2: identity. A customer can only touch their own bookings and bags.
    async def before_tool_callback(
        self,
        *,
        tool: BaseTool,
        tool_args: dict[str, Any],
        tool_context: Context,
    ) -> dict | None:
        ref = tool_args.get("booking_ref")
        if ref is None and "bag_tag" in tool_args:
            bag = BAGS.get(normalise_ref(tool_args["bag_tag"]))
            ref = bag["booking"] if bag else None
        if ref is None:
            return None
        booking = BOOKINGS.get(normalise_ref(ref))
        if booking is not None and booking["owner"] != tool_context.user_id:
            audit_log.warning(
                json.dumps(
                    {
                        "event": "ownership_denied",
                        "tool": tool.name,
                        "user_id": tool_context.user_id,
                    }
                )
            )
            # Same message as a missing booking: don't confirm that it exists.
            return {
                "status": "error",
                "error_message": "No booking found with that reference.",
            }
        return None

    # Layer 3: audit every state-changing action.
    async def after_tool_callback(
        self,
        *,
        tool: BaseTool,
        tool_args: dict[str, Any],
        tool_context: Context,
        result: dict,
    ) -> dict | None:
        if tool.name in WRITE_TOOLS:
            audit_log.info(
                json.dumps(
                    {
                        "event": "write_tool",
                        "tool": tool.name,
                        "args": tool_args,
                        "outcome": outcome(result),
                        "user_id": tool_context.user_id,
                        "invocation_id": tool_context.invocation_id,
                    },
                    default=str,
                )
            )
        return None

    # Layer 4: never echo a card number back, whatever the model produced.
    async def after_model_callback(
        self, *, callback_context: Context, llm_response: LlmResponse
    ) -> LlmResponse | None:
        if not llm_response.content or not llm_response.content.parts:
            return None
        changed = False
        for part in llm_response.content.parts:
            if part.text:
                for card in find_card_numbers(part.text):
                    part.text = part.text.replace(card, "[card number removed]")
                    changed = True
        return llm_response if changed else None
