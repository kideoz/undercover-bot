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
    """Установка вебхука - УПРОЩЕННАЯ ВЕРСИЯ"""
    try:
        # Для начала просто проверим, что маршрут работает
        domain = request.host_url.rstrip('/')
        webhook_url = f"{domain}/webhook/{BOT_TOKEN}"

        logger.info(f"Setting webhook to: {webhook_url}")

        return jsonify({
            "success": True,
            "message": "Webhook endpoint ready",
            "webhook_url": webhook_url,
            "bot_token": BOT_TOKEN[:10] + "..." if len(BOT_TOKEN) > 10 else BOT_TOKEN
        })

    except Exception as e:
        logger.error(f"Error in set_webhook: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route(f'/webhook/<token>', methods=['POST'])
def webhook(token):
    """Обработчик вебхуков"""
    if token != BOT_TOKEN:
        return jsonify({"error": "Invalid token"}), 403

    try:
        update = request.get_json()
        logger.info(f"Webhook received: {update}")

        # Просто логируем полученное обновление
        if update:
            logger.info(f"Update from user: {update.get('message', {}).get('from', {}).get('username', 'unknown')}")

        return 'ok'
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return 'error', 500


if __name__ == '__main__':
    app.run(debug=True)