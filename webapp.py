#!/usr/bin/env python3
"""
Webhook-версия бота для PythonAnywhere
"""
import os
import logging
from flask import Flask, request, jsonify
from bot.webhook_handler import setup_application
from dotenv import load_dotenv

load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Получаем токен бота
BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен в переменных окружения!")

# Настраиваем приложение
application = setup_application(BOT_TOKEN)


@app.route('/')
def index():
    """Главная страница для проверки работы"""
    return jsonify({
        "status": "online",
        "service": "Undercover Bot",
        "webhook": f"/webhook/{BOT_TOKEN}"
    })


@app.route(f'/webhook/{BOT_TOKEN}', methods=['POST'])
def webhook():
    """Обработчик вебхуков от Telegram"""
    try:
        # Получаем обновление от Telegram
        update_data = request.get_json()

        # Проверяем, что данные получены
        if update_data is None:
            logger.warning("Получен пустой запрос")
            return 'ok'

        logger.debug(f"Получено обновление: {update_data}")

        # Создаем объект Update из полученных данных
        update = type('Update', (), {'to_dict': lambda: update_data})()

        # В фоновом режиме обрабатываем обновление
        application.update_queue.put_nowait(update)

        return 'ok'
    except Exception as e:
        logger.error(f"Ошибка обработки вебхука: {e}")
        return 'error', 500


@app.route('/set_webhook', methods=['GET'])
def set_webhook():
    """Установка вебхука (вызвать один раз после деплоя)"""
    try:
        from telegram import Bot

        # Получаем домен PythonAnywhere
        domain = request.host_url.rstrip('/')

        # Формируем URL вебхука
        webhook_url = f"{domain}/webhook/{BOT_TOKEN}"

        # Устанавливаем вебхук
        bot = Bot(token=BOT_TOKEN)
        result = bot.set_webhook(webhook_url)

        return jsonify({
            "success": True,
            "webhook_url": webhook_url,
            "result": str(result)
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Проверка здоровья приложения"""
    return jsonify({"status": "healthy"})


if __name__ == '__main__':
    # Локальный запуск для тестирования
    app.run(debug=True, port=5000)