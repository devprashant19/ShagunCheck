"""Sync and resilient fallback tests preventing AppConfig drift and unhandled service errors."""
import base64
import json
import re
from pathlib import Path
from unittest.mock import patch

from analyzer.rules import CAUTION_THRESHOLD, RULES_VERSION, THRESHOLD
import api.handler as api_handler


ROOT = Path(__file__).resolve().parents[1]


def test_infra_appconfig_matches_bundled_rules():
    text = (ROOT / "infra" / "app.py").read_text(encoding="utf-8")
    m = re.search(r'content=json\.dumps\((\{[^}]+\})\)', text)
    assert m, "AppConfig hosted configuration payload missing in infra/app.py"
    cfg = json.loads(m.group(1).replace("True", "true").replace("False", "false"))
    assert cfg["rules_version"] == RULES_VERSION
    assert cfg["caution_threshold"] == CAUTION_THRESHOLD
    assert cfg["danger_threshold"] == THRESHOLD


def test_voice_intake_accepts_mp4_and_handles_transcribe_errors(monkeypatch):
    monkeypatch.setenv("BUCKET", "test-bucket")
    clip = base64.b64encode(b"fake-m4a-bytes").decode()
    event = {"httpMethod": "POST", "resource": "/checks/voice-intake", "body": json.dumps({"audio_b64": clip, "lang": "hi-IN", "format": "mp4"})}

    class BadTranscribe:
        def start_transcription_job(self, **_kw):
            raise RuntimeError("transcribe down")

    with patch.object(api_handler, "s3_client") as mock_s3, patch.object(api_handler.boto3, "client", return_value=BadTranscribe()):
        mock_s3.return_value.put_object.return_value = {}
        resp = api_handler.handler(event, None)
    assert resp["statusCode"] == 502
    assert "type what happened" in json.loads(resp["body"])["error"]


def test_screenshot_cost_degrade_flag_returns_graceful_502(monkeypatch):
    monkeypatch.setenv("AI_DEGRADE", "1")
    img = base64.b64encode(b"\x89PNG\r\n\x1a\n1234").decode()
    event = {"httpMethod": "POST", "resource": "/checks/screenshot", "body": json.dumps({"image_b64": img, "media_type": "image/png"})}
    resp = api_handler.handler(event, None)
    assert resp["statusCode"] == 502
    assert "cost guard" in json.loads(resp["body"])["error"]
