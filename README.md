# AI Lead Capture & Qualification Telegram Bot

A MVP AI Lead Qualification Telegram Bot with natural conversation, structured data extraction, webhook integration, and local fallback backup.

## Features
- **Conversational Qualification**: Uses Gemini Structured Outputs to talk naturally while extracting: Name, Contact, Service, Budget, Timeline, and Extra Details.
- **Webhook Integration**: Posts qualified leads as JSON to your n8n (or any other) webhook.
- **Fail-safe Backup**: If the webhook fails, leads are saved locally to `leads_backup.jsonl`.
- **Admin Notifications**: Optionally pings a manager/admin in Telegram whenever a new lead is captured.
- **Modular Structure**: Ready to be extended to WhatsApp or other platforms.

## Prerequisites
- Python 3.11+
- A Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- A Gemini API Key
- A Webhook URL (e.g., from n8n)

## Installation

1. Clone or download this repository.
2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Set up your environment variables:
   - Copy `.env.example` to `.env`
   - Fill in your API keys and configuration.

## Configuration (.env)
- `TELEGRAM_BOT_TOKEN`: Get this from @BotFather on Telegram.
- `GEMINI_API_KEY`: Your Gemini API key.
- `LLM_MODEL`: The model to use (default: `gemini-1.5-pro`).
- `WEBHOOK_URL`: The full URL where the bot should POST the JSON lead data. If using n8n, create a Webhook trigger node, set it to POST, and paste the test/production URL here.
- `ADMIN_CHAT_ID`: (Optional) Your personal Telegram user ID. If set, the bot will message you immediately when a new lead is qualified.

## Running the Bot

Run the main script:
```bash
python main.py
```

## How the Webhook Data Looks
When a lead is finished, the bot sends a `POST` request to `WEBHOOK_URL` with a `Content-Type: application/json` header. 
The payload looks like this:
```json
{
  "name": "John Doe",
  "contact": "john@example.com",
  "service_interested": "Web Development",
  "budget": "$1000 - $2000",
  "timeline": "Next month",
  "extra_details": "I need it built in React.",
  "telegram_user_id": 123456789,
  "telegram_username": "johndoe",
  "created_at": "2024-05-12T10:00:00Z"
}
```

## Future Extensibility
To add a WhatsApp bot, simply create a new folder `bot/whatsapp_handlers.py` and reuse `services/ai_service.py` and `services/webhook_service.py`. The AI logic is completely decoupled from the messaging platform!
