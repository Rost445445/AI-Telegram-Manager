# Autonomous AI Telegram Agent 🤖📱

An autonomous Telegram bot built with Python that functions as an intelligent channel manager. It automatically generates engaging content, sources relevant images, and schedules publications to a Telegram channel without human intervention.

## 🚀 Key Features
- **AI Content Generation:** Integrates with Google Gemini API to generate unique and engaging posts (e.g., fascinating animal facts).
- **Automated Image Sourcing:** Scrapes and downloads high-quality, relevant images from Wikipedia (with fallback logic to Reddit) to accompany the generated text.
- **Smart Publishing:** Automatically formats and sends the final post (text + image) directly to a designated Telegram channel using the Telegram Bot API.
- **Memory & Deduplication:** Maintains a local history file (`facts_history.txt`, up to 300 records) to ensure content is never duplicated.
- **Cloud-Ready (Keep-Alive):** Includes a built-in HTTP server (`BaseHTTPRequestHandler`) to prevent sleep states on free cloud hosting platforms like Render or Heroku.

## 🛠️ Tech Stack
- **Language:** Python
- **AI/LLM:** Google Gemini API (`google-genai`)
- **APIs:** Telegram Bot API, Wikipedia API, Reddit API (fallback)
- **Networking:** `requests`, `urllib.parse`, built-in `http.server`
- **Deployment:** Ready for cloud deployment with `.env` configurations.

## ⚙️ Installation & Setup
1. Clone the repository.
2. Install dependencies:
   ```bash
   pip install google-genai requests python-dotenv

Rename .env.example to .env and add your API keys (Telegram Token, Gemini Key).

Run the bot:

Bash
python tg_bot.py
🧠 Architecture Highlights
Error Handling & Fallbacks: If an image is not found on the primary source, the agent gracefully falls back to secondary sources or retries with a different topic.

Autonomous Loop: Designed to run continuously in a separate thread, fetching and posting content at scheduled intervals while the HTTP server keeps the container alive.