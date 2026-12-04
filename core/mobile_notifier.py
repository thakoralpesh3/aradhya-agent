"""24/7 Mobile Push Notifier for Aradhya (ntfy.sh, Telegram, and generic Webhook)."""

import json
import os
import urllib.request
from typing import Dict, Any, Optional


def notify_ntfy(
    title: str,
    message: str,
    topic: Optional[str] = None,
    server: str = "https://ntfy.sh",
    priority: str = "default",
) -> Dict[str, Any]:
    """Sends an instant Android push notification via ntfy.sh (works on Vivo phone with ntfy app)."""
    target_topic = topic or os.getenv("NTFY_TOPIC", "").strip()
    if not target_topic:
        return {"status": "skipped", "reason": "NTFY_TOPIC not configured"}

    url = f"{server.rstrip('/')}/{target_topic}"
    req = urllib.request.Request(
        url,
        data=message.encode("utf-8"),
        headers={"Title": title, "Priority": priority},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return {"status": "sent", "channel": "ntfy", "http_status": resp.status}


def notify_telegram(
    message: str,
    bot_token: Optional[str] = None,
    chat_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Sends a Telegram message to the configured user chat."""
    token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    cid = chat_id or os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not cid:
        return {"status": "skipped", "reason": "TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not configured"}

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": cid, "text": message}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return {"status": "sent", "channel": "telegram", "http_status": resp.status}


def notify_user(title: str, message: str, priority: str = "default") -> Dict[str, Any]:
    """Dispatches notification across all configured mobile channels (ntfy + Telegram)."""
    results = []
    for fn in (
        lambda: notify_ntfy(title, message, priority=priority),
        lambda: notify_telegram(f"[{title}]\n{message}"),
    ):
        try:
            results.append(fn())
        except Exception as e:
            results.append({"status": "error", "error": str(e)})
    return {"title": title, "results": results}


if __name__ == "__main__":
    import sys
    t = sys.argv[1] if len(sys.argv) > 1 else "Aradhya 24/7"
    m = sys.argv[2] if len(sys.argv) > 2 else "Task completed."
    print(json.dumps(notify_user(t, m)))
