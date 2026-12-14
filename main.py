"""Instagram caption generator powered by the Google Gemini API.

Run it interactively:

    python caption_bot.py

or generate for one topic and exit (handy for scripts and tests):

    python caption_bot.py --once "sunset at the beach" --tone funny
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

load_dotenv()

DEFAULT_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"

TONES: dict[str, str] = {
    "upbeat": "short, upbeat and energetic",
    "funny": "funny and playful, with a light joke",
    "professional": "professional and polished, suitable for a brand account",
    "casual": "casual and conversational, like a friend texting you",
}
DEFAULT_TONE = "upbeat"

# Fail fast on a dead connection, but ride out a transient 5xx.
HTTP_OPTIONS = types.HttpOptions(
    timeout=60_000,
    retry_options=types.HttpRetryOptions(attempts=3),
)

# Free tiers are rate-limited; keep at least this long between API calls.
MIN_SECONDS_BETWEEN_CALLS = 1.0


class CaptionError(Exception):
    """An error whose message is safe (and useful) to show to the user."""


def _api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or key.lower() in {"your-key-here", "your_api_key", "changeme"}:
        raise CaptionError(
            "No GEMINI_API_KEY found. Get a free key at "
            "https://aistudio.google.com/app/apikey, then put it in a file named "
            ".env next to this script as:\n    GEMINI_API_KEY=your-key-here\n"
            "and run the script from that same folder."
        )
    return key


def _build_prompt(topic: str, tone: str, options: int) -> str:
    style = TONES.get(tone, TONES[DEFAULT_TONE])
    return (
        f"Write {options} different Instagram captions about: {topic}.\n"
        f"Tone: {style}.\n"
        "Rules:\n"
        "- Each caption is at most two sentences and under 200 characters.\n"
        "- Give each caption a different hook or angle; do not reuse phrasing.\n"
        "- Add 1-2 fitting emojis and 3-5 relevant hashtags at the end.\n"
        "- Reply with a numbered list only, one caption per line, no preamble."
    )


_NUMBERING = re.compile(r"^\s*(?:\d+[.)]|[-*\u2022])\s*")


def _parse_options(text: str, limit: int) -> list[str]:
    """Pull clean caption strings out of the model's reply."""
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


class CaptionBot:
    """Thin wrapper around the Gemini client."""

    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self.model = model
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

    def generate_caption(
        self, topic: str, tone: str = DEFAULT_TONE, options: int = 3
    ) -> list[str]:
        """Return `options` caption strings for `topic`."""
        topic = (topic or "").strip()
        if not topic:
            raise CaptionError("Please give me a topic, for example: morning coffee.")
        if tone not in TONES:
            raise CaptionError(
                f"Unknown tone '{tone}'. Pick one of: {', '.join(sorted(TONES))}."
            )
        if not 1 <= options <= 5:
            raise CaptionError("Ask for between 1 and 5 caption options.")

        prompt = _build_prompt(topic, tone, options)
        self._throttle()
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.9),
            )
        finally:
            self._last_call = time.monotonic()

        text = getattr(response, "text", None) or ""
        captions = _parse_options(text, options)
        if not captions:
            raise CaptionError(
                "Gemini replied but I could not read any captions from it. "
                "Please try again with a more specific topic."
            )
        return captions


def _print_captions(topic: str, tone: str, captions: list[str]) -> None:
    print(f"\nTopic: {topic}  (tone: {tone})")
    for i, caption in enumerate(captions, 1):
        print(f"  {i}. {caption}")
    print()


def _format_cli_error(exc: Exception, model: str) -> str:
    if isinstance(exc, CaptionError):
        return str(exc)
    return _friendly_error(exc, model)


def run_once(bot: CaptionBot, topic: str, tone: str) -> int:
    """Generate one batch and exit. Returns a process exit code."""
    try:
        captions = bot.generate_caption(topic, tone=tone)
    except Exception as exc:
        print(f"\nOops: {_format_cli_error(exc, bot.model)}\n")
        return 1
    _print_captions(topic, tone, captions)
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


def main(argv: list[str] | None = None) -> int:
    _configure_output_encoding()
    parser = argparse.ArgumentParser(
        description="Generate Instagram caption options for a topic."
    )
    parser.add_argument(
        "--tone", choices=sorted(TONES), default=DEFAULT_TONE, help="Caption tone."
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL, help="Gemini model name (default: %(default)s)."
    )
    parser.add_argument(
        "--once", metavar="TOPIC", help="Generate captions for TOPIC and exit."
    )
    args = parser.parse_args(argv)

    bot = CaptionBot(model=args.model)
    if args.once is not None:
        return run_once(bot, args.once, args.tone)

    try:
        _api_key()  # fail fast with a friendly message instead of on first topic
    except CaptionError as exc:
        print(f"\nOops: {exc}\n")
        return 1

    print("Instagram Caption Bot")
    print(f"Tone: {args.tone} | Model: {args.model}")
    print("Type a topic and press Enter. Type 'quit' to exit.\n")

    try:
        while True:
            try:
                raw = input("Topic: ")
            except (EOFError, KeyboardInterrupt):
                print("\nBye!")
                break

            topic = raw.strip()
            if not topic:
                print("A topic is required - try something like 'hiking in the rain'.\n")
                continue
            if topic.casefold() in {"quit", "exit", "q"}:
                print("Bye!")
                break

            try:
                captions = bot.generate_caption(topic, tone=args.tone)
            except Exception as exc:
                print(f"Oops: {_format_cli_error(exc, bot.model)}\n")
                continue

            _print_captions(topic, args.tone, captions)
    except KeyboardInterrupt:
        print("\nBye!")

    return 0


if __name__ == "__main__":
    sys.exit(main())
