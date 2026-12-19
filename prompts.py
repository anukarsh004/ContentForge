"""Reusable prompt templates for ContentForge."""

from __future__ import annotations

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
