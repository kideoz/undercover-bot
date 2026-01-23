import os
import logging
import asyncio
import threading
from flask import Flask, request, jsonify
from telegram import Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Токен бота
BOT_TOKEN = os.getenv('BOT_TOKEN', 'ВАШ_ТОКЕН_ЗДЕСЬ')

# Импортируем обработчики
from bot.handlers import (
    start_command, new_game_command, help_command, rules_command,
    status_command, cancel_command, join_game_callback, start_game_callback,
    start_voting_callback, auto_setup_callback, manual_setup_callback,
    confirm_start_callback, elimination_callback, confirm_elimination_callback,
    handle_mrwhite_guess
)

# Глобальная переменная для Application
application = None
loop = None


def init_application():
    """Инициализация Application в отдельном потоке с event loop"""
    global application, loop

    if application is not None:
        return application

    # Создаем новый event loop для этого потока
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # Создаем Application
    application = Application.builder().token(BOT_TOKEN).build()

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

    # Запускаем инициализацию
    loop.run_until_complete(application.initialize())

    return application


# Запускаем инициализацию в отдельном потоке
def start_init_thread():
    """Запуск инициализации в фоновом потоке"""
    thread = threading.Thread(target=init_application, daemon=True)
    thread.start()
    return thread


# Запускаем инициализацию при старте
init_thread = start_init_thread()


@app.route('/')
def index():
    """Главная страница"""
    return jsonify({
        "status": "online",
        "service": "Undercover Bot",
        "webhook": f"/webhook/{BOT_TOKEN}"
    })


@app.route(f'/webhook/{BOT_TOKEN}', methods=['POST'])
def webhook():
    """Обработчик вебхуков"""
    try:
        if application is None:
            logger.warning("Application еще не инициализирована")
            return 'ok'

        update_data = request.get_json()

        # Создаем объект Update из данных
        update = Update.de_json(update_data, application.bot)

        # Обрабатываем обновление в отдельном потоке
        def process_update():
            try:
                loop.run_until_complete(application.process_update(update))
            except Exception as e:
                logger.error(f"Ошибка обработки обновления: {e}")

        thread = threading.Thread(target=process_update, daemon=True)
        thread.start()

        return 'ok'
    except Exception as e:
        logger.error(f"Ошибка обработки вебхука: {e}")
        return 'error', 500


@app.route('/set_webhook', methods=['GET'])
def set_webhook():
    """Установка вебхука (синхронная версия)"""
    try:
        from telegram import Bot
        import asyncio

        # Создаем нового бота для синхронного вызова
        bot = Bot(token=BOT_TOKEN)

        # Получаем домен
        domain = request.host_url.rstrip('/')
        webhook_url = f"{domain}/webhook/{BOT_TOKEN}"

        # Синхронная установка вебхука
        async def set_webhook_async():
            return await bot.set_webhook(webhook_url)

        # Запускаем в отдельном event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(set_webhook_async())
        loop.close()

        return jsonify({
            "success": True,
            "webhook_url": webhook_url,
            "result": str(result)
        })
    except Exception as e:
        logger.error(f"Ошибка установки вебхука: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Проверка здоровья"""
    if application is None:
        return jsonify({"status": "initializing"})
    return jsonify({"status": "healthy"})


if __name__ == '__main__':
    app.run(debug=True)