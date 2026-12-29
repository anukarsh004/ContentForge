"""Reusable prompt templates for ContentForge."""

from __future__ import annotations

import json

SYSTEM_PROMPT = (
    "You are ContentForge, a social media assistant that writes concise, "
    "platform-appropriate content. Follow the requested format exactly, stay on "
    "topic, avoid inventing facts, and return only the requested content with "
    "no preamble, labels, or commentary."
)

TONES: dict[str, str] = {
    "upbeat": "short, upbeat and energetic",
    "funny": "funny and playful, with a light joke",
    "professional": "professional and polished, suitable for a brand account",
    "casual": "casual and conversational, like a friend texting you",
}
DEFAULT_TONE = "upbeat"

TWEET_EXAMPLES: tuple[tuple[str, str], ...] = (
    (
        "learning to cook",
        "Burned the rice on Monday. Nailed a curry by Friday. Turns out the secret ingredient is just showing up again.",
    ),
    (
        "hiking in the rain",
        "Rain on the trail is not a setback - it is nature's free soundtrack. Ten muddy kilometres later, worth every step.",
    ),
)


def _with_adjustment(prompt: str, adjustment: str | None) -> str:
    adjustment = (adjustment or "").strip()
    if not adjustment:
        return prompt
    return f"{prompt}\n\nRevision instruction: {adjustment}. Apply it to the content you write."


def caption(
    topic: str,
    tone: str = DEFAULT_TONE,
    options: int = 3,
    adjustment: str | None = None,
) -> str:
    style = TONES.get(tone, TONES[DEFAULT_TONE])
    prompt = (
        f"Write {options} different Instagram captions about: {topic}.\n"
        f"Tone: {style}.\n"
        "Rules:\n"
        "- Each caption is at most two sentences and under 180 characters.\n"
        "- Give each caption a different hook or angle; do not reuse phrasing.\n"
        "- Do not include hashtags; they are added separately.\n"
        "- Add 1-2 fitting emojis.\n"
        "- Reply with a numbered list only, one caption per line, no preamble."
    )
    return _with_adjustment(prompt, adjustment)


def tweet(topic: str, few_shot: bool = True, adjustment: str | None = None) -> str:
    parts = [
        f"Write one tweet about: {topic}.",
        "",
        "Rules:",
        "- Single tweet, under 240 characters, one clear idea.",
        "- Punchy hook, natural voice, no hashtags, no quotation marks.",
        "- Return only the tweet text.",
    ]
    if few_shot:
        examples = "\n\n".join(
            f'Topic: "{example_topic}"\nTweet: {example_tweet}'
            for example_topic, example_tweet in TWEET_EXAMPLES
        )
        parts += ["", "Examples:", examples]
    return _with_adjustment("\n".join(parts), adjustment)


def blog_outline(topic: str, adjustment: str | None = None) -> str:
    prompt = (
        f"Write a blog post outline about: {topic}.\n"
        "Return it in exactly this format:\n"
        "Title: <post title>\n"
        "1. <section heading> - <one-line description>\n"
        "...\n"
        "Rules:\n"
        "- 4 to 6 numbered sections, numbered from 1 with no gaps.\n"
        "- Each section heading is short; each description is one line.\n"
        "- Return only the title and numbered sections, no preamble or extras."
    )
    return _with_adjustment(prompt, adjustment)


def hashtag_suggestions(topic: str) -> str:
    return (
        f"Suggest 5 to 8 relevant Instagram hashtags for: {topic}.\n"
        "Rules:\n"
        "- Single words or CamelCase phrases, each starting with #.\n"
        "- Return only the hashtags separated by spaces, no numbering or preamble."
    )


CALENDAR_EXAMPLE = (
    "[\n"
    '  {"day": "Monday", "type": "caption", "topic": "morning coffee", '
    '"text": "Rise and grind - great days start with a fresh brew. \\u2615", '
    '"hashtags": ["#MorningCoffee", "#MondayMotivation", "#CoffeeLovers"]}\n'
    "]"
)


def calendar(topics: list[str], days: list[str], tone: str = DEFAULT_TONE) -> str:
    style = TONES.get(tone, TONES[DEFAULT_TONE])
    return (
        "Create a social media content calendar for these days, in this order: "
        f"{', '.join(days)}.\n"
        f"Topics to cover: {', '.join(topics)}.\n"
        f"Tone: {style}.\n\n"
        "Respond with only valid JSON matching this schema - a JSON array with one "
        "object per day:\n"
        '{"day": "<day name>", "type": "caption" | "tweet" | "blog_outline", '
        '"topic": "<one of the topics>", "text": "<post content>", '
        '"hashtags": ["#Tag1", "#Tag2", "#Tag3"]}\n\n'
        "Example of the exact shape:\n"
        f"{CALENDAR_EXAMPLE}\n\n"
        "Rules:\n"
        "- One object per requested day, each day used exactly once and in the given order.\n"
        "- Spread the topics across the days; reuse a topic only if there are more days than topics.\n"
        "- 'type' must be exactly caption, tweet or blog_outline.\n"
        "- Caption and tweet text stay under 200 characters; blog_outline text is "
        "'Title: <title> | 1. <heading> | 2. <heading> | ...' with 3 to 5 headings.\n"
        "- 'hashtags' holds 3 to 5 strings starting with '#', or [] for blog_outline.\n"
        "- Valid JSON only: double quotes, no trailing commas, no markdown fences, no commentary."
    )


def calendar_repair(previous_response: str, problem: str, days: list[str]) -> str:
    excerpt = previous_response.strip()[:4000]
    return (
        "This was not valid JSON for the content calendar. The required shape is a "
        "JSON array with one object per day, each with the keys day, type, topic, "
        "text and hashtags, exactly like:\n"
        f"{CALENDAR_EXAMPLE}\n\n"
        f"Days required, in order: {', '.join(days)}.\n"
        f"Problem found: {problem}\n\n"
        "Your previous response was:\n"
        f"{excerpt}\n\n"
        "This was not valid JSON, please fix it and return only JSON."
    )


def calendar_day(
    item: dict, tone: str = DEFAULT_TONE, adjustment: str | None = None
) -> str:
    style = TONES.get(tone, TONES[DEFAULT_TONE])
    sample = json.dumps(
        [
            {
                "day": item.get("day", "Monday"),
                "type": item.get("type", "caption"),
                "topic": item.get("topic", ""),
                "text": "<new post content>",
                "hashtags": ["#Tag1", "#Tag2", "#Tag3"],
            }
        ],
        ensure_ascii=False,
    )
    hashtags = " ".join(item.get("hashtags") or []) or "(none)"
    prompt = (
        f"Rewrite the {item.get('day', '')} entry of a social media content calendar.\n"
        f"Keep the same content type ({item.get('type', '')}) and topic ({item.get('topic', '')}).\n"
        f"Current text: {item.get('text', '')}\n"
        f"Current hashtags: {hashtags}\n"
        f"Tone: {style}.\n\n"
        "Write a noticeably different version and respond with only valid JSON: a "
        "JSON array containing exactly one object in this shape:\n"
        f"{sample}\n\n"
        "Rules:\n"
        "- 'day', 'type' and 'topic' must stay unchanged.\n"
        "- Text stays under 200 characters; 'hashtags' holds 3 to 5 strings starting with '#'.\n"
        "- Valid JSON only: no markdown fences, no commentary."
    )
    return _with_adjustment(prompt, adjustment)
