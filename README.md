# ContentForge

A lightweight Python CLI powered by the Google Gemini API that generates Instagram captions, tweets, and blog outlines from a shared system prompt and reusable prompt templates, remembers what you generated in `history.json`, and builds a structured week-long content calendar as validated JSON in `calendar.json`.

```
Day        Type          Topic                 Text                                              Hashtags
---------  ------------  --------------------  ------------------------------------------------  ----------------------------
Monday     caption       morning coffee        Rise and grind! Fuel up for an amazing week with  #MorningCoffee
                                               your favorite brew. ☕                             #MondayMotivation
Tuesday    tweet         self-care             Take 10 minutes today just for YOU. Breathe,      #SelfCare #Wellness
                                               stretch, and reset! ✨
```

## Features

- **Three content types:** captions, tweets, and blog outlines
- **Prompt templates:** a shared system prompt plus parametrised templates for each content type in `prompts.py`
- **Few-shot tweets:** the tweet template includes two examples to guide length and style (compare with `--no-few-shot`)
- **Auto hashtags:** caption requests also generate 5-8 relevant hashtags and append them
- **Structured content calendar:** one JSON object per day covering your topics, validated against a schema and saved to `calendar.json`
- **Validation + retry:** malformed or incomplete JSON is sent back to the model with a fix instruction up to 2 times before failing
- **Calendar views & regeneration:** print the week's plan as a table, or redo a single day while the rest of the calendar stays unchanged
- **Persistent history:** every generated piece (type, topic, output, timestamp) is saved to `history.json` and reloaded on startup
- **Regenerate:** rerun the last request with a revision instruction such as `make it shorter`
- **Multiple tones for captions:** `upbeat` (default), `funny`, `professional`, and `casual`
- **Interactive menu & one-shot modes:** loop through the menu or pass `--once` / `--calendar` for a single run
- **Configurable model:** defaults to `gemini-3.5-flash-lite`, overridable via `--model` or `GEMINI_MODEL`
- **Built-in rate-limit spacing & error handling:** spaces consecutive requests by 1 second, retries transient 5xx errors, and prints clear messages for missing/invalid keys or quota limits

## Requirements

- Python 3.10 or newer
- A free Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/anukarsh004/ContentForge.git
cd ContentForge
```

### 2. Create a virtual environment and install dependencies

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Windows (Command Prompt):**

```bat
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure your API key

Copy `.env.example` to `.env` and add your Gemini API key:

```env
GEMINI_API_KEY=your-key-here
```

Optional: override the default model in `.env`:

```env
GEMINI_MODEL=gemini-3.5-flash-lite
```

> `.env` is listed in `.gitignore`, so your API key is never committed to Git.

## Usage

### Interactive mode

```bash
python main.py
```

Choose from the menu:

```
1) Caption
2) Tweet
3) Blog outline
4) View history
5) Regenerate last
6) Generate week calendar
7) View calendar
8) Regenerate calendar day
9) Quit
```

Each generation is saved to `history.json` as it happens and reloaded on the next startup. Option 5 reruns the last request with a revision instruction (press Enter to use `make it shorter`).

Option 6 asks for comma-separated topics and a day count (`7`, or `Monday,Tuesday,...`), generates one JSON object per day in a single request, validates it, saves it to `calendar.json`, and prints the week's table. Option 7 reads `calendar.json` back and prints it again. Option 8 asks for one day plus a revision instruction and replaces only that day's item, leaving the rest of the calendar unchanged.

### One-shot mode & options

```bash
python main.py --type caption --tone funny --once "sunset at the beach"
python main.py --type tweet --once "morning coffee"
python main.py --type tweet --no-few-shot --once "morning coffee"
python main.py --type blog_outline --once "hiking in the rain"
python main.py --model gemini-3.5-flash-lite --once "morning coffee"
python main.py --calendar "morning coffee, self-care tips, hiking in the rain" --days 7
python main.py --calendar "coffee, reading" --days 3
```

| Flag | Description | Default |
| --- | --- | --- |
| `--type` | Content type (`caption`, `tweet`, `blog_outline`) for `--once` | `caption` |
| `--tone` | Caption style (`upbeat`, `funny`, `professional`, `casual`) | `upbeat` |
| `--model` | Gemini model name | `GEMINI_MODEL` or `gemini-3.5-flash-lite` |
| `--once TOPIC` | Generate the chosen content type for `TOPIC` and exit | Interactive menu |
| `--calendar TOPICS` | Generate a content calendar for comma-separated `TOPICS` and exit | Interactive menu |
| `--days DAYS` | Days for `--calendar`: a number `1`-`7` or comma-separated day names | all 7 days |
| `--no-few-shot` | Omit the few-shot examples from tweet prompts | Examples included |

## Content calendar JSON

Each calendar item is a small flat object; the model is asked for a JSON array with one object per day:

```json
[
  {
    "day": "Monday",
    "type": "caption",
    "topic": "morning coffee",
    "text": "Rise and grind! Fuel up for an amazing week with your favorite brew. \u2615",
    "hashtags": ["#MorningCoffee", "#MondayMotivation", "#CoffeeLovers"]
  }
]
```

How the output is kept reliable:

- The prompt states "Respond with only valid JSON matching this schema" and includes an example of the exact shape.
- Markdown code fences and stray prose around the array are stripped before `json.loads` runs.
- `parse_and_validate` checks that every item is an object with all five required keys, that `day` is a real weekday and `type` is one of `caption` / `tweet` / `blog_outline`, that requested days appear exactly once, and that hashtags are normalised to `#Tag` strings.
- On any validation failure the previous response and the exact problem are sent back with "This was not valid JSON, please fix it and return only JSON", up to 2 retries, before giving up with a clear error.
- Validated items are written to `calendar.json` and loaded back into a list of dictionaries by `load_calendar`.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `No GEMINI_API_KEY found` | Create `.env` next to `main.py` with `GEMINI_API_KEY=...`, and run the script from that folder. |
| `The API key was rejected` | Verify `GEMINI_API_KEY` in `.env` has no extra quotes or spaces, or regenerate it in AI Studio. |
| `Rate limit or free-tier quota reached` | Wait a minute (or until your daily free-tier quota resets) and try again. |
| `The model ... is not available` | Pass another model with `--model <other-model>` or set `GEMINI_MODEL` in `.env`. |
| `Could not reach the Gemini API` | Check your internet connection or proxy settings and retry. |

## Project Structure

- `main.py` — CLI entry point, interactive menu, Gemini wrapper (`ContentForge`), calendar generation/retry, table rendering, output parsing, and error handling
- `prompts.py` — Shared system prompt and reusable templates for captions, tweets, blog outlines, hashtags, and JSON calendars (including the JSON repair and single-day rewrite prompts)
- `calendar_store.py` — Calendar schema constants, `parse_and_validate`, `validate_item`, `normalize_day`/`normalize_type`, and `save_calendar` / `load_calendar` for `calendar.json`
- `history.py` — `ContentHistory` class with JSON load/save via `history.json`
- `requirements.txt` — Pinned Python dependencies (`google-genai`, `python-dotenv`, etc.)
- `.env.example` — Template for your local `.env` file
- `.gitignore` — Excludes `.env`, `venv/`, `history.json`, `calendar.json`, and Python cache files from Git
