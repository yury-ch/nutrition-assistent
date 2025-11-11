# AI Nutrition Coach

Flask web application inspired by the IBM "AI Calorie Coach" lab. It accepts a meal image, calls OpenAI's GPT-4o mini multimodal model, and responds with estimated calories, macronutrients, ingredient guesses, and dietary tips.

## Prerequisites

- Python 3.11+
- OpenAI API key with access to GPT-4o mini responses endpoint

## Setup

1. Create and activate the virtual environment (matches the lab instructions):
   ```bash
   python3.11 -m venv my_env
   source my_env/bin/activate
   ```
2. Install the project dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in your secrets:
   ```bash
   cp .env.example .env
   # edit .env and add OPENAI_API_KEY
   ```

## Running the app

1. Enable the environment if it is not already active:
   ```bash
   source my_env/bin/activate
   ```
2. Export Flask variables (optional when using `.env`):
   ```bash
   export FLASK_APP=app.py
   export FLASK_ENV=development
   ```
3. Start the web server:
   ```bash
   flask run --port 5000
   ```
4. Open the preview link on port 5000. Upload a food photo and wait for the GPT-4o mini analysis.

## Notes

- Maximum upload size is 5&nbsp;MB and the app automatically downsizes large images before sending them to the model.
- Responses are displayed as Markdown-friendly HTML. If the model output looks off, refresh the page and try again with a clearer picture.
- To switch to a different provider/model, adjust the `client.responses.create` call in `app.py`.
