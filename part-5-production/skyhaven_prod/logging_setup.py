"""Send the audit log to stdout as JSON, which Cloud Run ships to Cloud Logging.

Cloud Logging parses a JSON line into a structured entry and maps the
"severity" field, so audit events become filterable fields, e.g.
jsonPayload.event="ownership_denied".
"""

import json
import logging
import sys

from .config import POLICY_VERSION


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        try:
            payload = json.loads(record.getMessage())
        except ValueError:
            payload = {"message": record.getMessage()}
        payload.update(
            severity=record.levelname,
            logger=record.name,
            policy_version=POLICY_VERSION,
        )
        return json.dumps(payload, default=str)


audit = logging.getLogger("skyhaven.audit")
if not audit.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    audit.addHandler(handler)
    audit.setLevel(logging.INFO)
    audit.propagate = False
