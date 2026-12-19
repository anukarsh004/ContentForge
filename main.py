"""ContentForge - generate captions, tweets and blog outlines with Gemini.

Run it interactively:

    python main.py

or generate one piece and exit:

    python main.py --type tweet --once "morning coffee"
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

import prompts
from history import ContentHistory
from prompts import DEFAULT_TONE, TONES

load_dotenv()

DEFAULT_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"

HTTP_OPTIONS = types.HttpOptions(
    timeout=60_000,
    retry_options=types.HttpRetryOptions(attempts=3),
)

MIN_SECONDS_BETWEEN_CALLS = 1.0

CONTENT_TYPES = ("caption", "tweet", "blog_outline")
TYPE_LABELS = {
    "caption": "Caption",
    "tweet": "Tweet",
    "blog_outline": "Blog outline",
}
MENU_TYPES = {"1": "caption", "2": "tweet", "3": "blog_outline"}
DEFAULT_ADJUSTMENT = "make it shorter"


class ContentError(Exception):
    """An error whose message is safe (and useful) to show to the user."""


def _api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or key.lower() in {"your-key-here", "your_api_key", "changeme"}:
        raise ContentError(
            "No GEMINI_API_KEY found. Get a free key at "
            "https://aistudio.google.com/app/apikey, then put it in a file named "
            ".env next to this script as:\n    GEMINI_API_KEY=your-key-here\n"
            "and run the script from that same folder."
        )
    return key


def _require_topic(topic: str) -> str:
    cleaned = (topic or "").strip()
    if not cleaned:
        raise ContentError("Please give me a topic, for example: morning coffee.")
    return cleaned


_NUMBERING = re.compile(r"^\s*(?:\d+[.)]|[-*\u2022])\s*")
_HASHTAGS = re.compile(r"#[A-Za-z_][A-Za-z0-9_]*")


def _parse_options(text: str, limit: int) -> list[str]:
    captions: list[str] = []
    seen: set[str] = set()
    for raw_line in text.splitlines():
        line = _NUMBERING.sub("", raw_line).strip().strip("\"'")
        if not line:
            continue
        key = line.casefold()
        if key in seen:
            continue
        seen.add(key)
        captions.append(line)
        if len(captions) >= limit:
            break
    return captions


def _parse_hashtags(text: str, limit: int = 8) -> list[str]:
    tags: list[str] = []
    seen: set[str] = set()
    for tag in _HASHTAGS.findall(text):
        key = tag.casefold()
        if key in seen:
            continue
        seen.add(key)
        tags.append(tag)
        if len(tags) >= limit:
            break
    return tags


def _format_captions(captions: list[str]) -> str:
    return "\n".join(f"{i}. {caption}" for i, caption in enumerate(captions, 1))


def _clean_tweet(text: str) -> str:
    cleaned = " ".join(text.split())
    cleaned = cleaned.strip("\"'")
    cleaned = re.sub(r"^Tweet:\s*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip("\"'").strip()


def _clean_outline(text: str) -> str:
    lines = [line.rstrip() for line in text.strip().splitlines()]
    if lines and lines[0].strip().startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(line for line in lines if line.strip()).strip()


def _friendly_error(exc: Exception, model: str | None = None) -> str:
    """Translate SDK/network failures into something a human can act on."""
    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        if code in (400, 401, 403, 498):
            return (
                "The API key was rejected. Check GEMINI_API_KEY in your .env file "
                "and make sure it is copied exactly, with no quotes or spaces."
            )
        if code == 429:
            return (
                "Rate limit or free-tier quota reached. Wait a minute (or until "
                "tomorrow) and try again."
            )
        if code == 404:
            shown = model or "that model"
            return (
                f"The model '{shown}' is not available to this API key (it may be "
                "retired). Choose another with --model, e.g. gemini-3.5-flash-lite."
            )
        if code and int(code) >= 500:
            return "The Gemini service is having trouble right now. Try again shortly."
        return f"Gemini returned an error: {exc}"
    if isinstance(exc, (TimeoutError, ConnectionError, OSError)):
        return "Could not reach the Gemini API. Check your internet connection and try again."
    return f"Something went wrong while talking to Gemini: {type(exc).__name__}: {exc}"


class ContentForge:
    """Thin wrapper around the Gemini client."""

    def __init__(self, model: str = DEFAULT_MODEL, few_shot: bool = True) -> None:
        self.model = model
        self.few_shot = few_shot
        self._client: genai.Client | None = None
        self._last_call = 0.0

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            self._client = genai.Client(api_key=_api_key(), http_options=HTTP_OPTIONS)
        return self._client

    def _throttle(self) -> None:
        wait = MIN_SECONDS_BETWEEN_CALLS - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)

    def _generate(self, prompt: str, temperature: float = 0.9) -> str:
        self._throttle()
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=prompts.SYSTEM_PROMPT,
                    temperature=temperature,
                ),
            )
        finally:
            self._last_call = time.monotonic()

        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise ContentError("Gemini replied but returned no text. Please try again.")
        return text

    def generate_caption(
        self,
        topic: str,
        tone: str = DEFAULT_TONE,
        options: int = 3,
        adjustment: str | None = None,
    ) -> str:
        topic = _require_topic(topic)
        if tone not in TONES:
            raise ContentError(
                f"Unknown tone '{tone}'. Pick one of: {', '.join(sorted(TONES))}."
            )
        if not 1 <= options <= 5:
            raise ContentError("Ask for between 1 and 5 caption options.")

        text = self._generate(prompts.caption(topic, tone, options, adjustment))
        captions = _parse_options(text, options)
        if not captions:
            raise ContentError(
                "Gemini replied but I could not read any captions from it. "
                "Please try again with a more specific topic."
            )
        hashtags = self._suggest_hashtags(topic)
        if hashtags:
            tag_line = " ".join(hashtags)
            captions = [f"{caption} {tag_line}".strip() for caption in captions]
        return _format_captions(captions)

    def _suggest_hashtags(self, topic: str) -> list[str]:
        try:
            text = self._generate(prompts.hashtag_suggestions(topic), temperature=0.7)
        except Exception:
            return []
        return _parse_hashtags(text)

    def generate_tweet(self, topic: str, adjustment: str | None = None) -> str:
        topic = _require_topic(topic)
        text = self._generate(
            prompts.tweet(topic, few_shot=self.few_shot, adjustment=adjustment)
        )
        tweet = _clean_tweet(text)
        if not tweet:
            raise ContentError("Gemini replied but returned an empty tweet. Please try again.")
        return tweet

    def generate_blog_outline(self, topic: str, adjustment: str | None = None) -> str:
        topic = _require_topic(topic)
        text = self._generate(
            prompts.blog_outline(topic, adjustment=adjustment), temperature=0.8
        )
        outline = _clean_outline(text)
        if not outline:
            raise ContentError("Gemini replied but returned an empty outline. Please try again.")
        return outline


def generate_content(
    bot: ContentForge,
    content_type: str,
    topic: str,
    tone: str = DEFAULT_TONE,
    adjustment: str | None = None,
) -> str:
    if content_type == "caption":
        return bot.generate_caption(topic, tone=tone, adjustment=adjustment)
    if content_type == "tweet":
        return bot.generate_tweet(topic, adjustment=adjustment)
    if content_type == "blog_outline":
        return bot.generate_blog_outline(topic, adjustment=adjustment)
    raise ContentError(f"Unknown content type '{content_type}'.")


def _print_result(entry: dict) -> None:
    label = TYPE_LABELS.get(entry["type"], entry["type"])
    header = f"\n{label}: {entry['topic']}"
    if entry.get("tone"):
        header += f"  (tone: {entry['tone']})"
    if entry.get("adjustment"):
        header += f"  (revision: {entry['adjustment']})"
    print(header)
    for line in entry["output"].splitlines():
        print(f"  {line}")
    print()


def _record_and_save(
    history: ContentHistory,
    content_type: str,
    topic: str,
    output: str,
    *,
    tone: str | None = None,
    adjustment: str | None = None,
) -> dict:
    entry = history.add(
        content_type, topic, output, tone=tone, adjustment=adjustment
    )
    if not history.save():
        print(
            f"\nWarning: could not write {history.path.name}; "
            "history is kept in memory for this session."
        )
    return entry


def _show_history(history: ContentHistory) -> None:
    if not history.entries:
        print("\nNo history yet. Generate something first.\n")
        return
    print(f"\nHistory ({len(history.entries)} entries, saved to {history.path.name}):")
    for index, entry in enumerate(history.entries, 1):
        label = TYPE_LABELS.get(entry.get("type", ""), entry.get("type", "?"))
        print(f"\n{index}. [{entry['timestamp']}] {label} - {entry['topic']}")
        for line in str(entry.get("output", "")).splitlines():
            print(f"   {line}")
    print()


def _format_cli_error(exc: Exception, model: str) -> str:
    if isinstance(exc, ContentError):
        return str(exc)
    return _friendly_error(exc, model)


def run_once(
    bot: ContentForge,
    history: ContentHistory,
    content_type: str,
    topic: str,
    tone: str,
) -> int:
    """Generate one piece and exit. Returns a process exit code."""
    try:
        output = generate_content(bot, content_type, topic, tone=tone)
    except Exception as exc:
        print(f"\nOops: {_format_cli_error(exc, bot.model)}\n")
        return 1
    entry = _record_and_save(
        history,
        content_type,
        topic,
        output,
        tone=tone if content_type == "caption" else None,
    )
    _print_result(entry)
    return 0


def _configure_output_encoding() -> None:
    """Emojis in captions crash cp1252 consoles; force UTF-8 when we can."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass


def _prompt(label: str) -> str | None:
    try:
        return input(label).strip()
    except (EOFError, KeyboardInterrupt):
        return None


def _regenerate_last(bot: ContentForge, history: ContentHistory, tone: str) -> None:
    last = history.last()
    if last is None:
        print("\nNothing to regenerate yet. Generate something first.\n")
        return
    instruction = _prompt(f"Revision instruction [{DEFAULT_ADJUSTMENT}]: ")
    if instruction is None:
        raise KeyboardInterrupt
    adjustment = instruction or DEFAULT_ADJUSTMENT
    saved_tone = last.get("tone", tone)
    try:
        output = generate_content(
            bot,
            last["type"],
            last["topic"],
            tone=saved_tone,
            adjustment=adjustment,
        )
    except Exception as exc:
        print(f"Oops: {_format_cli_error(exc, bot.model)}\n")
        return
    entry = _record_and_save(
        history,
        last["type"],
        last["topic"],
        output,
        tone=last.get("tone"),
        adjustment=adjustment,
    )
    _print_result(entry)


def run_interactive(bot: ContentForge, history: ContentHistory, tone: str) -> int:
    print("ContentForge")
    print(
        f"Tone: {tone} | Model: {bot.model} | "
        f"History: {len(history.entries)} previous entries ({history.path.name})\n"
    )

    try:
        while True:
            print("1) Caption")
            print("2) Tweet")
            print("3) Blog outline")
            print("4) View history")
            print("5) Regenerate last")
            print("6) Quit")

            choice = _prompt("Choose an option: ")
            if choice is None:
                print("\nBye!")
                break
            if choice in {"6", "q", "quit", "exit"}:
                print("Bye!")
                break
            if choice == "4":
                _show_history(history)
                continue
            if choice == "5":
                _regenerate_last(bot, history, tone)
                continue
            content_type = MENU_TYPES.get(choice)
            if content_type is None:
                print("Please choose 1-6.\n")
                continue

            topic = _prompt("Topic: ")
            if topic is None:
                print("\nBye!")
                break
            if not topic:
                print("A topic is required - try something like 'hiking in the rain'.\n")
                continue

            try:
                output = generate_content(bot, content_type, topic, tone=tone)
            except Exception as exc:
                print(f"Oops: {_format_cli_error(exc, bot.model)}\n")
                continue

            entry = _record_and_save(
                history,
                content_type,
                topic,
                output,
                tone=tone if content_type == "caption" else None,
            )
            _print_result(entry)
    except KeyboardInterrupt:
        print("\nBye!")
    finally:
        history.save()

    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_output_encoding()
    parser = argparse.ArgumentParser(
        description="Generate captions, tweets and blog outlines for a topic."
    )
    parser.add_argument(
        "--tone", choices=sorted(TONES), default=DEFAULT_TONE, help="Caption tone."
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL, help="Gemini model name (default: %(default)s)."
    )
    parser.add_argument(
        "--type",
        dest="content_type",
        choices=CONTENT_TYPES,
        default="caption",
        help="Content type for --once (default: %(default)s).",
    )
    parser.add_argument(
        "--once", metavar="TOPIC", help="Generate content for TOPIC and exit."
    )
    parser.add_argument(
        "--no-few-shot",
        action="store_true",
        help="Omit few-shot examples from tweet prompts.",
    )
    args = parser.parse_args(argv)

    try:
        _api_key()
    except ContentError as exc:
        print(f"\nOops: {exc}\n")
        return 1

    bot = ContentForge(model=args.model, few_shot=not args.no_few_shot)
    history = ContentHistory()

    if args.once is not None:
        return run_once(bot, history, args.content_type, args.once, args.tone)
    return run_interactive(bot, history, args.tone)


if __name__ == "__main__":
    sys.exit(main())
