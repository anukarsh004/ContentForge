# ContentForge

A lightweight Python CLI powered by the Google Gemini API that generates Instagram captions, tweets, and blog outlines from a shared system prompt and reusable prompt templates. It also remembers what you generated in `history.json`.

```
Blog outline: morning coffee on a rainy day  (revision: make it shorter)
  Title: Rain and Brews
  1. The Sound - Embracing the cozy rhythm of falling rain outside the window.
  2. The Pour - Enjoying the slow, intentional ritual of morning coffee preparation.
  3. The Steam - Savoring the rising warmth and rich aroma against the chill.
  4. The Pause - Relishing a quiet moment to read or watch the storm before the day begins.
```

## Features

- **Three content types:** captions, tweets, and blog outlines
- **Prompt templates:** a shared system prompt plus parametrised templates for each content type in `prompts.py`
- **Few-shot tweets:** the tweet template includes two examples to guide length and style (compare with `--no-few-shot`)
- **Auto hashtags:** caption requests also generate 5-8 relevant hashtags and append them
- **Persistent history:** every generated piece (type, topic, output, timestamp) is saved to `history.json` and reloaded on startup
- **Regenerate:** rerun the last request with a revision instruction such as `make it shorter`
- **Multiple tones for captions:** `upbeat` (default), `funny`, `professional`, and `casual`
- **Interactive menu & one-shot modes:** loop through the menu or pass `--once` for a single run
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
6) Quit
```

Each generation is saved to `history.json` as it happens and reloaded on the next startup. Option 5 reruns the last request with a revision instruction (press Enter to use `make it shorter`).

### One-shot mode & options

```bash
python main.py --type caption --tone funny --once "sunset at the beach"
python main.py --type tweet --once "morning coffee"
python main.py --type tweet --no-few-shot --once "morning coffee"
python main.py --type blog_outline --once "hiking in the rain"
python main.py --model gemini-3.5-flash-lite --once "morning coffee"
```

| Flag | Description | Default |
| --- | --- | --- |
| `--type` | Content type (`caption`, `tweet`, `blog_outline`) for `--once` | `caption` |
| `--tone` | Caption style (`upbeat`, `funny`, `professional`, `casual`) | `upbeat` |
| `--model` | Gemini model name | `GEMINI_MODEL` or `gemini-3.5-flash-lite` |
| `--once TOPIC` | Generate the chosen content type for `TOPIC` and exit | Interactive menu |
| `--no-few-shot` | Omit the few-shot examples from tweet prompts | Examples included |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `No GEMINI_API_KEY found` | Create `.env` next to `main.py` with `GEMINI_API_KEY=...`, and run the script from that folder. |
| `The API key was rejected` | Verify `GEMINI_API_KEY` in `.env` has no extra quotes or spaces, or regenerate it in AI Studio. |
| `Rate limit or free-tier quota reached` | Wait a minute (or until your daily free-tier quota resets) and try again. |
| `The model ... is not available` | Pass another model with `--model <other-model>` or set `GEMINI_MODEL` in `.env`. |
| `Could not reach the Gemini API` | Check your internet connection or proxy settings and retry. |

## Project Structure

- `main.py` — CLI entry point, interactive menu, Gemini wrapper (`ContentForge`), output parsing, and error handling
- `prompts.py` — Shared system prompt and reusable templates for captions, tweets, blog outlines, and hashtags
- `history.py` — `ContentHistory` class with JSON load/save via `history.json`
- `requirements.txt` — Pinned Python dependencies (`google-genai`, `python-dotenv`, etc.)
- `.env.example` — Template for your local `.env` file
- `.gitignore` — Excludes `.env`, `venv/`, `history.json`, and Python cache files from Git
