"""Runtime configuration, read from the environment.

Limits are business decisions: operations can change them per environment
(staging, production) without a code change, and every audit line records them.
"""

import os

REFUND_APPROVAL_THRESHOLD = float(
    os.getenv("SKYHAVEN_REFUND_APPROVAL_THRESHOLD", "150")
)
REFUND_HARD_LIMIT = float(os.getenv("SKYHAVEN_REFUND_HARD_LIMIT", "1000"))
POLICY_VERSION = os.getenv("SKYHAVEN_POLICY_VERSION", "2026-12-01")
