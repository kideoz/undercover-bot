import os
import logging
from flask import Flask, request, jsonify

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Токен бота из переменных окружения
BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    # Попробуем прочитать из .env файла
    try:
        with open('.env', 'r') as f:
            for line in f:
                if line.startswith('BOT_TOKEN='):
                    BOT_TOKEN = line.strip().split('=', 1)[1]
                    break
    except:
        BOT_TOKEN = 'NOT_SET'

logger.info(f"BOT_TOKEN loaded: {BOT_TOKEN[:10]}...")


@app.route('/')
def index():
    """Главная страница"""
    return jsonify({
        "status": "online",
        "service": "Undercover Bot",
        "python_version": "3.10",
        "webhook_url": f"/webhook/{BOT_TOKEN}",
        "set_webhook_url": "/set_webhook"
    })


@app.route('/health', methods=['GET'])
def health_check():
    """Проверка здоровья"""
    return jsonify({
        "status": "healthy",
        "bot_token_set": BOT_TOKEN != 'NOT_SET'
    })


@app.route('/set_webhook', methods=['GET'])
def set_webhook():
    """Установка вебхука с Telegram API"""
    try:
        from telegram import Bot

        logger.info(f"Setting webhook with token: {BOT_TOKEN[:10]}...")

        bot = Bot(token=BOT_TOKEN)
        domain = request.host_url.rstrip('/')
        webhook_url = f"{domain}/webhook/{BOT_TOKEN}"

        # Синхронная установка вебхука
        logger.info(f"Calling bot.set_webhook({webhook_url})")
        success = bot.set_webhook(webhook_url)
        logger.info(f"Telegram response: {success}")

        return jsonify({
            "success": True,
            "webhook_url": webhook_url,
            "telegram_response": str(success),
            "message": "Webhook установлен успешно!"
        })

    except Exception as e:
        logger.error(f"Error setting webhook: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "Ошибка установки вебхука"
        }), 500


@app.route(f'/webhook/<token>', methods=['POST'])
def webhook(token):
    """Обработчик вебхуков"""
    if token != BOT_TOKEN:
        logger.warning(f"Invalid token received: {token}")
        return jsonify({"error": "Invalid token"}), 403

    try:
        update = request.get_json()
        logger.info(f"Webhook received: {update}")

        # Определяем тип обновления
        if 'message' in update:
            user = update['message'].get('from', {})
            text = update['message'].get('text', '')
            logger.info(f"Message from {user.get('username', 'unknown')}: {text}")

            # Простейший ответ
            if text == '/start':
                # Здесь будет логика ответа
                logger.info("Start command received")

        elif 'callback_query' in update:
            logger.info(f"Callback query: {update['callback_query'].get('data', 'unknown')}")

        return 'ok'
    except Exception as e:
        logger.error(f"Webhook error: {e}", exc_info=True)
        return 'error', 500

if __name__ == '__main__':
    app.run(debug=True)