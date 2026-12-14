# Instagram Caption Bot

A small command-line app that asks the Google Gemini API for three different
Instagram captions about any topic you type, then loops until you quit.

```
Topic: morning coffee on a rainy day

Topic: morning coffee on a rainy day  (tone: upbeat)
  1. Rain outside means extra caffeine inside! Let's crush this cozy day. #RainyDayVibes #CoffeeLover
  2. Stormy weather has nothing on this espresso boost. Time to seize the day, rain or shine.
  3. Puddles out, power up! This mug is my ultimate superhero cape today. #CoffeeTime #MorningEnergy
```

## Requirements

- Python 3.10 or newer
- A free Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

The free tier is rate limited (requests per minute and per day). If you hit a
quota error, wait a minute and try again - the app already spaces consecutive
requests by about a second.

## 1. Get an API key

1. Go to <https://aistudio.google.com/app/apikey> and sign in with a Google account.
2. Click **Create API key** and copy the value it gives you.
3. Note the free-tier limits shown on the Gemini API pricing page for your project.

## 2. Install

From the project folder:

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

On macOS or Linux the activate step is `source venv/bin/activate`.

## 3. Configure the key

Copy `.env.example` to `.env` and replace the placeholder:

```
GEMINI_API_KEY=your-key-here
```

`.env` is listed in `.gitignore`, so it is never committed. If you clone this
repository somewhere else, you have to create your own `.env` - the key is not
in the repo (and not in its history).

Optional: set `GEMINI_MODEL` (or pass `--model`) to use a different model. The
default is `gemini-3.5-flash-lite`.

## 4. Run

```bat
python caption_bot.py
```

Type a topic and press Enter to get three caption options. Type `quit` (or
`exit`, `q`, or press Ctrl+C) to stop.

Other ways to run it:

```bat
python caption_bot.py --tone funny
python caption_bot.py --tone professional
python caption_bot.py --once "sunset at the beach" --tone casual
```

Tones: `upbeat` (default), `funny`, `professional`, `casual`.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| "No GEMINI_API_KEY found" | Create `.env` next to `caption_bot.py` with `GEMINI_API_KEY=...`, and run the script from that folder (or activate the venv from it). |
| "The API key was rejected" | The key is wrong, revoked, or has quotes/spaces. Copy it again from AI Studio. |
| "Rate limit or free-tier quota reached" | Wait a minute (or until your daily quota resets). |
| "The model ... is not available" | The model was retired. Run `python caption_bot.py --model <other-model>` or set `GEMINI_MODEL` in `.env`. You can list models with:<br>`python -c "import os;from dotenv import load_dotenv;load_dotenv();from google import genai;print(*[m.name for m in genai.Client(api_key=os.environ['GEMINI_API_KEY']).models.list()], sep='\n')"` |
| "Could not reach the Gemini API" | Check your internet connection / proxy, then retry. |

## Files

- `caption_bot.py` - the app (API wrapper, error handling, CLI loop)
- `requirements.txt` - pinned dependencies
- `.env.example` - template for your local `.env`
- `.gitignore` - keeps `.env`, the venv, and caches out of Git
