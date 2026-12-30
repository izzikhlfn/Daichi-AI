# Daichi-AI

This is my first project making an AI web application. I built this project with the help of **ChatGPT Free**, integrating multiple **free-tier AI providers** into one chat interface.

## Supported AI Providers (Free Tier)
- **OpenRouter**
- **Google Gemini**
- **Groq**

## Tech Stack
- **Backend:** Python
- **Database:** SQLite (local `*.db` files are ignored in Git)
- **Frontend:** HTML, CSS, JavaScript

## Project Structure
- `app/database.py` — Database setup and connection
- `app/routers/chat.py` — Chat API routes
- `app/routers/providers.py` — AI provider management routes
- `app/services/ai.py` — AI generation logic
- `app/services/provider_manager.py` — Multi-provider switching/handling
- `templates/` — HTML templates
- `static/` — CSS and JavaScript assets

## Local Setup
1. Clone this repository:
   git clone [https://github.com/izzikhlfn/Daichi-AI.git](https://github.com/izzikhlfn/Daichi-AI.git)
   cd Daichi-AI
2. Create and activate a virtual environment:
   python3 -m venv .venv
   source .venv/bin/activate
3. Install dependencies (if requirements.txt is available):
   pip install -r requirements.txt
4. Create a `.env` file in the root folder and add your own API keys for OpenRouter, Gemini, and Groq (never commit `.env` to Git).
5. Run the application locally.

## Notes
- Sensitive and local files (`.env`, `*.db`, `*.backup*`, `.venv/`) are excluded via `.gitignore`.
