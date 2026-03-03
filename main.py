import requests
import asyncio
import logging
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram import Update

with open('api.txt', 'r') as f:
    telegramApiKey = f.readline().strip()
    CMCApiKey = f.readline().strip()

BOT_TOKEN = telegramApiKey
CMC_TOKEN = CMCApiKey

PRICE_INTERVAL = 60 * 60 # 1 час

CHAT_ID = None

logging.basicConfig(level=logging.INFO)

async def get_crypto_price(symbol):
    url = "https://pro-api.coinmarketcap.com/v1/cryptocurrency/quotes/latest"
    params = {
        'symbol': symbol,
        'convert': 'USD'
    }
    headers = {
        'Accepts': 'application/json',
        'X-CMC_PRO_API_KEY': CMC_TOKEN
    }
    
    loop = asyncio.get_event_loop()
    response = await loop.run_in_executor(None, lambda: requests.get(url, headers=headers, params=params))
    data = response.json()
    return data['data'][symbol]['quote']['USD']['price']

async def build_prices_message():
    btc = await get_crypto_price("BTC")
    eth = await get_crypto_price("ETH")
    sol = await get_crypto_price("SOL")

    return (
        "📊 Цены:\n\n"
        f"BTC: ${btc:.2f}\n"
        f"ETH: ${eth:.2f}\n"
        f"SOL: ${sol:.2f}"
    )

async def prices_loop(app):
    global CHAT_ID
    
    await asyncio.sleep(5)

    while True:
        try:
            if CHAT_ID:
                text = await build_prices_message()
                await app.bot.send_message(CHAT_ID, text)
                logging.info(f"Prices sent to {CHAT_ID}")
            else:
                logging.warning("CHAT_ID not set yet")
        except Exception as e:
            logging.exception(f"Price loop error: {e}")

        await asyncio.sleep(PRICE_INTERVAL)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global CHAT_ID
    chat_id = update.effective_chat.id
    CHAT_ID = chat_id
    await update.message.reply_text(
        f"Бот запущен! Ваш chat_id = {chat_id}\n"
        f"Цены будут отправляться каждые 2 часа"
    )

async def prices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        text = await build_prices_message()
        await update.message.reply_text(text)
    except Exception as e:
        await update.message.reply_text(f"Ошибка получения цен: {e}")

async def post_init(application):
    asyncio.create_task(prices_loop(application))

def main():
    app = ApplicationBuilder() \
        .token(BOT_TOKEN) \
        .post_init(post_init) \
        .build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("prices", prices))
    
    # Запускаем бота
    app.run_polling()

if __name__ == "__main__":
    main()  # Убрали asyncio.run()