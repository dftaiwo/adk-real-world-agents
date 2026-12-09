"""Offline tests for the production additions: configuration and JSON logs."""

import importlib
import json
import logging

from skyhaven_prod import config, policies
from skyhaven_prod.logging_setup import JsonFormatter


def test_limits_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("SKYHAVEN_REFUND_APPROVAL_THRESHOLD", "50")
    importlib.reload(config)
    importlib.reload(policies)
    try:
        assert policies.refund_needs_approval("SKY7Q2", 60, "r") is True
    finally:
        monkeypatch.delenv("SKYHAVEN_REFUND_APPROVAL_THRESHOLD")
        importlib.reload(config)
        importlib.reload(policies)
    assert policies.refund_needs_approval("SKY7Q2", 60, "r") is False


def test_audit_lines_are_structured_for_cloud_logging():
    record = logging.LogRecord(
        "skyhaven.audit",
        logging.WARNING,
        __file__,
        1,
        json.dumps({"event": "ownership_denied", "user_id": "u1"}),
        None,
        None,
    )
    line = json.loads(JsonFormatter().format(record))
    assert line["event"] == "ownership_denied"
    assert line["severity"] == "WARNING"
    assert line["policy_version"] == config.POLICY_VERSION
