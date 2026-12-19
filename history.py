"""Generated-content history with JSON persistence."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

HISTORY_FILE = Path(__file__).with_name("history.json")
REQUIRED_KEYS = ("type", "topic", "output", "timestamp")


class ContentHistory:
    def __init__(self, path: str | Path = HISTORY_FILE) -> None:
        self.path = Path(path)
        self.entries: list[dict] = []
        self.load()

    def add(
        self,
        content_type: str,
        topic: str,
        output: str,
        *,
        tone: str | None = None,
        adjustment: str | None = None,
    ) -> dict:
        entry = {
            "type": content_type,
            "topic": topic,
            "output": output,
            "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        }
        if tone:
            entry["tone"] = tone
        if adjustment:
            entry["adjustment"] = adjustment
        self.entries.append(entry)
        return entry

    def last(self) -> dict | None:
        return self.entries[-1] if self.entries else None

    def load(self) -> None:
        self.entries = []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(data, list):
            return
        for item in data:
            if isinstance(item, dict) and all(key in item for key in REQUIRED_KEYS):
                self.entries.append(item)

    def save(self) -> bool:
        try:
            payload = json.dumps(self.entries, indent=2, ensure_ascii=False)
            self.path.write_text(payload, encoding="utf-8")
            return True
        except OSError:
            return False
