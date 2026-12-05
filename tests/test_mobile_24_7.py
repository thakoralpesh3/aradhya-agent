import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.mobile_notifier import notify_ntfy, notify_telegram, notify_user
from cloud_mobile_bridge.mobile_agent_server import EMBEDDED_HTML_PORTAL, handle_complete_task_endpoint, TaskCompleteRequest


def test_notify_ntfy_skips_without_topic(monkeypatch):
    monkeypatch.delenv("NTFY_TOPIC", raising=False)
    res = notify_ntfy("Title", "Body")
    assert res["status"] == "skipped"


def test_notify_user_sends_both_channels(monkeypatch):
    monkeypatch.setenv("NTFY_TOPIC", "aradhya-test-topic")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    mock_resp = MagicMock()
    mock_resp.__enter__.return_value = MagicMock(status=200)
    with patch("core.mobile_notifier.urllib.request.urlopen", return_value=mock_resp):
        res = notify_user("Done", "All tasks finished")
    assert len(res["results"]) == 2
    assert all(r["status"] == "sent" for r in res["results"])


def test_mobile_portal_has_voice_mic_and_tts():
    assert "toggleVoiceInput" in EMBEDDED_HTML_PORTAL
    assert "speakReply" in EMBEDDED_HTML_PORTAL
    assert "SpeechRecognition" in EMBEDDED_HTML_PORTAL


def test_complete_task_triggers_notification():
    with patch("cloud_mobile_bridge.mobile_agent_server.agent_instance.complete_task", return_value=True), \
         patch("core.mobile_notifier.notify_user") as notify_mock:
        res = handle_complete_task_endpoint(TaskCompleteRequest(task_id="t1", result="Finished", success=True))
    assert res["status"] == "updated"
    notify_mock.assert_called_once()


def test_pwa_routes_serve_manifest_and_sw():
    from fastapi.testclient import TestClient
    from cloud_mobile_bridge.mobile_agent_server import app
    client = TestClient(app)
    assert client.get("/").status_code == 200
    m = client.get("/manifest.webmanifest")
    assert m.status_code == 200
    assert m.json()["display"] == "standalone"
    sw = client.get("/sw.js")
    assert sw.status_code == 200
    assert "skipWaiting" in sw.text
    assert client.get("/api/status").status_code == 200
