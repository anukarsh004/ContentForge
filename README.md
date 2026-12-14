# ContentForge

A lightweight Python CLI tool powered by the Google Gemini API that generates three distinct Instagram caption options for any topic, complete with fitting emojis and hashtags.

```
Topic: morning coffee on a rainy day

Topic: morning coffee on a rainy day  (tone: upbeat)
  1. Rain outside means extra caffeine inside! Let's crush this cozy day. #RainyDayVibes #CoffeeLover
  2. Stormy weather has nothing on this espresso boost. Time to seize the day, rain or shine.
  3. Puddles out, power up! This mug is my ultimate superhero cape today. #CoffeeTime #MorningEnergy
```

## Features

- **Multiple tones:** `upbeat` (default), `funny`, `professional`, and `casual`
- **Interactive & one-shot modes:** Loop through topics interactively or pass `--once` for a single run
- **Configurable model:** Defaults to `gemini-3.5-flash-lite`, overridable via `--model` or `GEMINI_MODEL`
- **Built-in rate-limit spacing & error handling:** Spaces consecutive requests by 1 second, retries transient 5xx errors, and prints clear messages for missing/invalid keys or quota limits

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

Enter a topic when prompted and press **Enter**. Type `quit`, `exit`, `q`, or press `Ctrl+C` to stop.

### One-shot mode & options

```bash
python main.py --tone funny
python main.py --tone professional
python main.py --once "sunset at the beach" --tone casual
python main.py --model gemini-3.5-flash-lite --once "morning coffee"
```

| Flag | Description | Default |
| --- | --- | --- |
| `--tone` | Caption style (`upbeat`, `funny`, `professional`, `casual`) | `upbeat` |
| `--model` | Gemini model name | `GEMINI_MODEL` or `gemini-3.5-flash-lite` |
| `--once TOPIC` | Generate captions for `TOPIC` and exit | Interactive loop |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `No GEMINI_API_KEY found` | Create `.env` next to `main.py` with `GEMINI_API_KEY=...`, and run the script from that folder. |
| `The API key was rejected` | Verify `GEMINI_API_KEY` in `.env` has no extra quotes or spaces, or regenerate it in AI Studio. |
| `Rate limit or free-tier quota reached` | Wait a minute (or until your daily free-tier quota resets) and try again. |
| `The model ... is not available` | Pass another model with `--model <other-model>` or set `GEMINI_MODEL` in `.env`. |
| `Could not reach the Gemini API` | Check your internet connection or proxy settings and retry. |

## Project Structure

- `main.py` — CLI entry point, Gemini API wrapper (`CaptionBot`), prompt builder, and error handling
- `requirements.txt` — Pinned Python dependencies (`google-genai`, `python-dotenv`, etc.)
- `.env.example` — Template for your local `.env` file
- `.gitignore` — Excludes `.env`, `venv/`, and Python cache files from Git
