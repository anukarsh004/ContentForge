"""Structured content calendar: JSON schema, validation and persistence."""

from __future__ import annotations

import json
import re
from pathlib import Path

CALENDAR_FILE = Path(__file__).with_name("calendar.json")

DAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
VALID_TYPES = ("caption", "tweet", "blog_outline")
REQUIRED_KEYS = ("day", "type", "topic", "text", "hashtags")

_TYPE_ALIASES = {
    "captions": "caption",
    "tweets": "tweet",
    "blogoutline": "blog_outline",
    "outline": "blog_outline",
    "blog": "blog_outline",
}


class CalendarError(Exception):
    """Raised when calendar text cannot be parsed or does not match the schema."""


def normalize_day(value: str) -> str | None:
    key = str(value).strip().casefold()
    if not key:
        return None
    for day in DAYS:
        if key == day.casefold() or (len(key) >= 3 and day.casefold().startswith(key)):
            return day
    return None


def normalize_type(value: str) -> str | None:
    key = re.sub(r"[\s\-]+", "_", str(value).strip().lower()).strip("_")
    key = _TYPE_ALIASES.get(key, key)
    return key if key in VALID_TYPES else None


def strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if not cleaned.startswith("```"):
        return cleaned
    lines = cleaned.splitlines()[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _load_json(text: str) -> object:
    cleaned = strip_code_fences(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    for opener, closer in (("[", "]"), ("{", "}")):
        start, end = cleaned.find(opener), cleaned.rfind(closer)
        if 0 <= start < end:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise CalendarError("the response is not valid JSON")


def _unwrap(data: object) -> list:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("calendar", "items", "days", "posts", "week"):
            value = data.get(key)
            if isinstance(value, list):
                return value
        if all(key in data for key in REQUIRED_KEYS):
            return [data]
    raise CalendarError("expected a JSON array of content items")


def _normalize_hashtags(value: object, position: int) -> list[str]:
    if isinstance(value, str):
        raw = value.split()
    elif isinstance(value, list):
        raw = value
    else:
        raise CalendarError(f"item {position} has 'hashtags' that is not a list")

    tags: list[str] = []
    seen: set[str] = set()
    for tag in raw:
        if not isinstance(tag, str):
            raise CalendarError(f"item {position} has a non-string hashtag")
        body = re.sub(r"[^A-Za-z0-9_]", "", tag.strip().lstrip("#"))
        if not body:
            continue
        cleaned = f"#{body}"
        key = cleaned.casefold()
        if key not in seen:
            seen.add(key)
            tags.append(cleaned)
    return tags


def validate_item(item: object, position: int) -> dict:
    if not isinstance(item, dict):
        raise CalendarError(f"item {position} is not a JSON object")
    missing = [key for key in REQUIRED_KEYS if key not in item]
    if missing:
        raise CalendarError(
            f"item {position} is missing required key(s): {', '.join(missing)}"
        )

    day = normalize_day(item["day"])
    if day is None:
        raise CalendarError(
            f"item {position} has unknown day {item['day']!r}; "
            f"expected one of {', '.join(DAYS)}"
        )
    content_type = normalize_type(item["type"])
    if content_type is None:
        raise CalendarError(
            f"item {position} has unknown type {item['type']!r}; "
            f"expected one of {', '.join(VALID_TYPES)}"
        )
    topic = str(item["topic"]).strip()
    if not topic:
        raise CalendarError(f"item {position} has an empty 'topic'")
    text = str(item["text"]).strip()
    if not text:
        raise CalendarError(f"item {position} has an empty 'text'")
    hashtags = _normalize_hashtags(item["hashtags"], position)
    return {
        "day": day,
        "type": content_type,
        "topic": topic,
        "text": text,
        "hashtags": hashtags,
    }


def parse_and_validate(
    response_text: str, days: list[str] | None = None
) -> list[dict]:
    raw_items = _unwrap(_load_json(response_text))
    if not raw_items:
        raise CalendarError("the JSON array is empty; expected one item per day")

    items: list[dict] = []
    problems: list[str] = []
    for position, raw in enumerate(raw_items, 1):
        try:
            items.append(validate_item(raw, position))
        except CalendarError as exc:
            problems.append(str(exc))
    if problems:
        raise CalendarError("; ".join(problems))

    if days is not None:
        expected = [normalize_day(day) or str(day) for day in days]
        counts: dict[str, int] = {}
        for item in items:
            counts[item["day"]] = counts.get(item["day"], 0) + 1
        duplicates = [day for day, count in counts.items() if count > 1]
        missing = [day for day in expected if day not in counts]
        extra = [day for day in counts if day not in expected]
        day_problems = []
        if duplicates:
            day_problems.append(f"duplicate day(s): {', '.join(duplicates)}")
        if missing:
            day_problems.append(f"missing day(s): {', '.join(missing)}")
        if extra:
            day_problems.append(f"unexpected day(s): {', '.join(extra)}")
        if day_problems:
            raise CalendarError("; ".join(day_problems))
        order = {day: i for i, day in enumerate(expected)}
        items.sort(key=lambda item: order[item["day"]])
    return items


def save_calendar(items: list[dict], path: str | Path = CALENDAR_FILE) -> bool:
    try:
        payload = json.dumps(items, indent=2, ensure_ascii=False)
        Path(path).write_text(payload, encoding="utf-8")
        return True
    except OSError:
        return False


def load_calendar(path: str | Path = CALENDAR_FILE) -> list[dict]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    items: list[dict] = []
    for raw in data:
        try:
            items.append(validate_item(raw, len(items) + 1))
        except CalendarError:
            continue
    return items
