import os
import logging
import asyncio
import threading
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

# Глобальная переменная для event loop
loop = None
application = None


def init_telegram_app():
    """Инициализация Telegram Application в фоновом потоке"""
    global application, loop

    try:
        from telegram.ext import Application as TelegramApplication
        from telegram.ext import CommandHandler, CallbackQueryHandler, MessageHandler, filters
        from bot.handlers import (
            start_command, new_game_command, help_command, rules_command,
            status_command, cancel_command, join_game_callback, start_game_callback,
            start_voting_callback, auto_setup_callback, manual_setup_callback,
            confirm_start_callback, elimination_callback, confirm_elimination_callback,
            handle_mrwhite_guess
        )

        # Создаем новый event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Создаем Application
        application = TelegramApplication.builder().token(BOT_TOKEN).build()

        # Добавляем обработчики
        application.add_handler(CommandHandler('start', start_command))
        application.add_handler(CommandHandler('help', help_command))
        application.add_handler(CommandHandler('newgame', new_game_command))
        application.add_handler(CommandHandler('rules', rules_command))
        application.add_handler(CommandHandler('status', status_command))
        application.add_handler(CommandHandler('cancel', cancel_command))

        application.add_handler(CallbackQueryHandler(join_game_callback, pattern="^join_game$"))
        application.add_handler(CallbackQueryHandler(start_game_callback, pattern="^start_game$"))
        application.add_handler(CallbackQueryHandler(start_voting_callback, pattern="^start_voting$"))
        application.add_handler(CallbackQueryHandler(auto_setup_callback, pattern="^auto_setup"))
        application.add_handler(
            CallbackQueryHandler(manual_setup_callback, pattern="^(increase|decrease|toggle|auto_balance|info)"))
        application.add_handler(
            CallbackQueryHandler(manual_setup_callback, pattern='^(back_to|manual_setup|game_settings)'))
        application.add_handler(CallbackQueryHandler(confirm_start_callback, pattern="^confirm_start$"))
        application.add_handler(CallbackQueryHandler(elimination_callback, pattern="^(eliminate|skip|end_game)"))
        application.add_handler(CallbackQueryHandler(confirm_elimination_callback, pattern="^confirm_"))

        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_mrwhite_guess))

        # Инициализируем
        loop.run_until_complete(application.initialize())

        logger.info("Telegram Application инициализирован")

    except Exception as e:
        logger.error(f"Ошибка инициализации Telegram Application: {e}", exc_info=True)


# Запускаем инициализацию в фоновом потоке
init_thread = threading.Thread(target=init_telegram_app, daemon=True)
init_thread.start()


@app.route('/')
def index():
    """Главная страница"""
    return jsonify({
        "status": "online",
        "service": "Undercover Bot",
        "python_version": "3.10",
        "webhook_url": f"/webhook/{BOT_TOKEN}",
        "set_webhook_url": "/set_webhook",
        "telegram_app_ready": application is not None
    })


@app.route('/health', methods=['GET'])
def health_check():
    """Проверка здоровья"""
    return jsonify({
        "status": "healthy" if application else "initializing",
        "bot_token_set": BOT_TOKEN != 'NOT_SET',
        "telegram_app_ready": application is not None
    })


@app.route('/set_webhook', methods=['GET'])
def set_webhook():
    """Установка вебхука с Telegram API - ИСПРАВЛЕННАЯ ВЕРСИЯ"""
    try:
        from telegram import Bot

        logger.info(f"Setting webhook with token: {BOT_TOKEN[:10]}...")

        bot = Bot(token=BOT_TOKEN)
        domain = request.host_url.rstrip('/')
        webhook_url = f"{domain}/webhook/{BOT_TOKEN}"

        logger.info(f"Calling bot.set_webhook({webhook_url})")

        # Асинхронная установка вебхука
        async def set_webhook_async():
            return await bot.set_webhook(webhook_url)

        # Запускаем в отдельном event loop
        webhook_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(webhook_loop)
        result = webhook_loop.run_until_complete(set_webhook_async())
        webhook_loop.close()

        logger.info(f"Telegram response: {result}")

        return jsonify({
            "success": True,
            "webhook_url": webhook_url,
            "telegram_response": str(result),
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

    if application is None:
        logger.warning("Telegram Application еще не инициализирован")
        return 'ok'

    try:
        update_data = request.get_json()
        logger.info(f"Webhook received: {update_data}")

        # Обрабатываем обновление в отдельном потоке
        def process_update():
            try:
                from telegram import Update
                update = Update.de_json(update_data, application.bot)
                loop.run_until_complete(application.process_update(update))
            except Exception as e:
                logger.error(f"Ошибка обработки обновления: {e}", exc_info=True)

        thread = threading.Thread(target=process_update, daemon=True)
        thread.start()

        return 'ok'
    except Exception as e:
        logger.error(f"Webhook error: {e}", exc_info=True)
        return 'error', 500


if __name__ == '__main__':
    app.run(debug=True)