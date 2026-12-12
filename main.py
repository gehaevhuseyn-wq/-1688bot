import os
import logging
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ["BOT_TOKEN"]
WEBHOOK_URL = os.environ["WEBHOOK_URL"]
SECRET = os.environ["WEBHOOK_SECRET"]

def get_cny_rate():
    try:
        r = requests.get("https://www.cbr-xml-daily.ru/daily_json.js", timeout=10)
        return float(r.json()["Valute"]["CNY"]["Value"])
    except Exception as e:
        logging.error(f"rate error: {e}")
        return 13.5

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Бот для 1688.\n\n"
        "Отправь цену в юанях (например: 158.5)\n"
        "Или /rate — текущий курс ЦБ."
    )

async def rate_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    r = get_cny_rate()
    await update.message.reply_text(f"Курс ЦБ: 1 CNY = {r:.4f} RUB")

async def handle_msg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().replace(",", ".")
    try:
        cny = float(text)
        r = get_cny_rate()
        rub = cny * r
        await update.message.reply_text(
            f"💴 {cny} CNY\n📊 Курс: {r:.4f}\n🇷🇺 Итого: {rub:.2f} RUB"
        )
    except ValueError:
        await update.message.reply_text("Отправь число (цена в юанях) или /rate")

application = Application.builder().token(TOKEN).build()
application.add_handler(CommandHandler("start", start))
application.add_handler(CommandHandler("rate", rate_cmd))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_msg))

app = FastAPI()

@app.on_event("startup")
async def startup():
    await application.initialize()
    await application.start()
    await application.set_webhook(url=WEBHOOK_URL, secret_token=SECRET)
    logging.info("Webhook set OK")

@app.post("/webhook")
async def webhook(request: Request):
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != SECRET:
        return JSONResponse(status_code=403, content={"error": "forbidden"})
    update = Update.de_json(await request.json(), application.bot)
    await application.process_update(update)
    return JSONResponse(content={"ok": True})

@app.get("/")
async def health():
    return {"status": "bot alive"}
