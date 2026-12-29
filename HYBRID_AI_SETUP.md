# NEXUS AI — Hybrid AI setup

## What changed
- Existing Python/Pandas analytics remain the source of truth for calculations.
- When a question is not understood by the deterministic parser, the optional OpenAI layer converts it into a restricted calculation plan.
- The backend validates the plan and executes it locally with Pandas.
- If configured, AI can explain a verified result in plain language.
- Only the question and dataset schema (column names and data types) are sent for intent parsing; raw dataset rows are not sent by this feature. Verified result summaries are sent for optional explanation.

## Enable the optional AI layer
1. Install updated dependencies from the project root: `pip install -r requirements.txt`
2. Create `backend/.env` (copy `.env.example`) and set `OPENAI_API_KEY` to your own API key.
3. Set `OPENAI_MODEL=gpt-5.5` or another model available to your API account.
4. Restart the backend.
5. Open `http://127.0.0.1:8000/ai-status` to check the configuration.

If no API key is set, all existing Python analytics continue to work. Never commit or share your `.env` file.
