import os
import logging
import asyncio
import threading
from flask import Flask, request, jsonify

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Токен бота
BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    try:
        with open('.env', 'r') as f:
            for line in f:
                if line.startswith('BOT_TOKEN='):
                    BOT_TOKEN = line.strip().split('=', 1)[1]
                    break
    except:
        BOT_TOKEN = 'NOT_SET'

logger.info(f"BOT_TOKEN loaded: {BOT_TOKEN[:10]}...")

# Импортируем оригинальные обработчики
try:
    from bot.handlers import (
        start_command, new_game_command, help_command, rules_command,
        status_command, cancel_command, join_game_callback, start_game_callback,
        start_voting_callback, auto_setup_callback, manual_setup_callback,
        confirm_start_callback, elimination_callback, confirm_elimination_callback,
        handle_mrwhite_guess, active_games
    )

    logger.info("✅ Оригинальные обработчики импортированы")
except Exception as e:
    logger.error(f"❌ Ошибка импорта обработчиков: {e}")
    active_games = {}

# Telegram Application
application = None


def init_telegram_app():
    """Инициализация Telegram Application"""
    global application

    try:
        from telegram.ext import Application as TelegramApplication
        from telegram.ext import CommandHandler, CallbackQueryHandler, MessageHandler, filters

        # Создаем event loop для этого потока
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Создаем Application
        application = TelegramApplication.builder().token(BOT_TOKEN).build()

        # Добавляем ВСЕ обработчики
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
        logger.info("✅ Telegram Application инициализирован")

    except Exception as e:
        logger.error(f"❌ Ошибка инициализации: {e}", exc_info=True)


# Запускаем инициализацию в фоне
init_thread = threading.Thread(target=init_telegram_app, daemon=True)
init_thread.start()


@app.route('/')
def index():
    return jsonify({
        "status": "online",
        "service": "Undercover Bot",
        "active_games": len(active_games) if 'active_games' in globals() else 0,
        "endpoints": ["/health", "/set_webhook", f"/webhook/{BOT_TOKEN}"]
    })


@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "telegram_app_ready": application is not None,
        "active_games": len(active_games) if 'active_games' in globals() else 0
    })


@app.route('/set_webhook', methods=['GET'])
def set_webhook():
    """Установка вебхука через Telegram API"""
    try:
        import requests

        # Получаем домен
        domain = request.host_url.rstrip('/')
        webhook_url = f"{domain}/webhook/{BOT_TOKEN}"

        logger.info(f"Setting webhook to: {webhook_url}")

        # Устанавливаем вебхук через Telegram API
        telegram_api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
        data = {"url": webhook_url}

        response = requests.post(telegram_api_url, json=data, timeout=10)
        result = response.json()

        success = result.get("ok", False)

        return jsonify({
            "success": success,
            "webhook_url": webhook_url,
            "response": result,
            "message": "Webhook установлен успешно!" if success else "Ошибка установки вебхука"
        })

    except Exception as e:
        logger.error(f"Error setting webhook: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route(f'/webhook/{BOT_TOKEN}', methods=['POST'])
def webhook():
    """Обработчик вебхуков"""
    if not application:
        logger.warning("Application еще не инициализирован")
        return 'ok'

    try:
        update_data = request.get_json()

        # Обрабатываем в отдельном потоке
        def process_update():
            try:
                from telegram import Update

                # Создаем отдельный event loop для обработки
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

                # Создаем объект Update
                update = Update.de_json(update_data, application.bot)

                # Обрабатываем обновление
                loop.run_until_complete(application.process_update(update))
                loop.close()

            except Exception as e:
                logger.error(f"Ошибка обработки обновления: {e}")

        # Запускаем обработку в фоне
        thread = threading.Thread(target=process_update, daemon=True)
        thread.start()

        return 'ok'

    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return 'error', 500


if __name__ == '__main__':
    app.run(debug=True)