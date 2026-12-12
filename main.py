
import os
import httpx
from fastapi import FastAPI, Request, HTTPException

app = FastAPI()

BOT_TOKEN = os.environ["BOT_TOKEN"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
AI_API_KEY = os.environ["AI_API_KEY"]
AI_BASE_URL = os.environ["AI_BASE_URL"]
AI_MODEL = os.environ["AI_MODEL"]

TELEGRAM = f"https://api.telegram.org/bot{BOT_TOKEN}"

@app.get("/")
async def home():
    return {"status": "BotAI ChatPro is running"}

async def ask_ai(message):
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            f"{AI_BASE_URL.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {AI_API_KEY}"},
            json={
                "model": AI_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": "Bạn là BotAI, trợ lý thân thiện, trả lời bằng tiếng Việt."
                    },
                    {"role": "user", "content": message}
                ]
            }
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

async def send_message(chat_id, text):
    async with httpx.AsyncClient(timeout=30) as client:
        await client.post(
            f"{TELEGRAM}/sendMessage",
            json={"chat_id": chat_id, "text": text[:4000]}
        )

@app.post("/telegram/{secret}")
async def telegram_webhook(secret: str, request: Request):
    if secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403)

    data = await request.json()
    message = data.get("message")

    if not message or not message.get("text"):
        return {"ok": True}

    chat_id = message["chat"]["id"]
    text = message["text"]

    if text.startswith("/start"):
        await send_message(
            chat_id,
            "Xin chào! Mình là BotAI 🤖 Hãy nhắn tin để trò chuyện nhé!"
        )
        return {"ok": True}

    if text.startswith("/help"):
        await send_message(chat_id, "Bạn cứ gửi tin nhắn để trò chuyện với AI!")
        return {"ok": True}

    try:
        answer = await ask_ai(text)
    except Exception:
        answer = "AI đang bận, bạn thử lại sau nhé!"

    await send_message(chat_id, answer)
    return {"ok": True}

@app.on_event("startup")
async def setup_webhook():
    base = os.environ["RENDER_EXTERNAL_URL"].rstrip("/")
    url = f"{base}/telegram/{WEBHOOK_SECRET}"

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{TELEGRAM}/setWebhook",
            json={"url": url}
        )
        response.raise_for_status()
