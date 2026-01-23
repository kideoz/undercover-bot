import os
import logging
import requests
from flask import Flask, request, jsonify

# Настройка логирования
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

# Импортируем обработчики
try:
    from bot.handlers import active_games, word_manager

    logger.info("Handlers imported successfully")
except Exception as e:
    logger.error(f"Error importing handlers: {e}")
    active_games = {}
    word_manager = None


def send_telegram_message(chat_id: int, text: str, parse_mode: str = "HTML"):
    """Отправка сообщения через Telegram API"""
    try:
        telegram_api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        data = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode
        }

        response = requests.post(telegram_api_url, json=data, timeout=10)
        return response.json()
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        return None


@app.route('/')
def index():
    return jsonify({
        "status": "online",
        "service": "Undercover Bot",
        "webhook_url": f"/webhook/{BOT_TOKEN}"
    })


@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "active_games": len(active_games) if 'active_games' in globals() else 0
    })


@app.route('/set_webhook', methods=['GET'])
def set_webhook():
    """Установка вебхука"""
    try:
        domain = request.host_url.rstrip('/')
        webhook_url = f"{domain}/webhook/{BOT_TOKEN}"

        telegram_api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
        data = {"url": webhook_url}

        response = requests.post(telegram_api_url, json=data, timeout=10)
        result = response.json()

        return jsonify({
            "success": result.get("ok", False),
            "webhook_url": webhook_url,
            "response": result
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route(f'/webhook/{BOT_TOKEN}', methods=['POST'])
def webhook():
    """Основной обработчик вебхуков"""
    try:
        update = request.get_json()

        # Определяем тип обновления
        if 'message' in update:
            message = update['message']
            chat_id = message['chat']['id']
            text = message.get('text', '').strip()
            user = message.get('from', {})
            username = user.get('username', user.get('first_name', 'unknown'))

            logger.info(f"Message from {username} ({chat_id}): {text}")

            # Обработка команд
            if text.startswith('/'):
                # Убираем имя бота из команды (если есть)
                if '@' in text:
                    command = text.split('@')[0].lower()
                else:
                    command = text.split()[0].lower() if ' ' in text else text.lower()

                logger.info(f"Processing command: {command}")

                if command == '/start':
                    response_text = (
                        "👋 Привет! Я бот для игры в Undercover!\n\n"
                        "Добавьте меня в групповой чат и используйте команду /newgame "
                        "чтобы начать игру!\n\n"
                        "Используйте /help, чтобы увидеть все команды."
                    )
                    send_telegram_message(chat_id, response_text)

                elif command == '/help':
                    help_text = """
🎮 <b>Undercover Bot - Помощь</b>

<b>Основные команды:</b>
/start - Запустить бота
/newgame - Начать новую игру (админы)
/status - Статус игры
/rules - Правила игры
/help - Эта справка
/cancel - Отменить игру

<b>Как играть:</b>
1. Админ создает игру (/newgame)
2. Игроки присоединяются через кнопку
3. Админ настраивает роли и начинает игру
4. Каждому игроку приходит слово (кроме Mr. White)
5. Игроки обсуждают, пытаясь понять кто есть кто
6. Админ запускает голосование
7. Выбывший игрок раскрывает свою роль всем
8. Если выбыл Mr. White - он пытается угадать слово
9. Игра продолжается до определения победителя
                    """
                    send_telegram_message(chat_id, help_text)

                elif command == '/rules':
                    rules_text = """
📚 <b>Правила игры Undercover</b>

<b>Подготовка:</b>
1. Админ создает игру
2. Игроки присоединяются
3. Бот случайно распределяет роли:
   • Мирные жители (одинаковое слово)
   • Undercover (другое слово)
   • Mr. White (не знает слова)

<b>Ход игры:</b>
1. Каждый игрок получает свое слово в ЛС (кроме Mr. White)
2. Игроки обсуждают, пытаясь понять, у кого какое слово
3. Админ запускает голосование
4. Игроки обсуждают и приходят к консенсусу
5. Админ выбирает игрока на выбывание

<b>При выбывании:</b>
• Всем раскрывается ТОЛЬКО роль игрока
• НЕ раскрывается его слово
• Если выбыл Mr. White - он пытается угадать слово

<b>Победа:</b>
• Все Undercover и Mr. White выбыли → побеждают мирные
• Все мирные выбыли → побеждают Undercover
• Mr. White угадал слово → побеждает только он
                    """
                    send_telegram_message(chat_id, rules_text)

                elif command == '/newgame':
                    response_text = "🎮 Чтобы создать игру, добавьте меня в групповой чат и используйте /newgame там!"
                    send_telegram_message(chat_id, response_text)

                elif command == '/status':
                    response_text = "ℹ️ В этом чате нет активной игры. Создайте игру в групповом чате с помощью /newgame"
                    send_telegram_message(chat_id, response_text)

                elif command == '/cancel':
                    response_text = "❌ В этом чате нет активной игры для отмены."
                    send_telegram_message(chat_id, response_text)

                elif command == '/health':  # Добавляем обработку /health
                    response_text = "✅ Бот работает! Проверить статус можно на https://kideoz.pythonanywhere.com/health"
                    send_telegram_message(chat_id, response_text)

                else:
                    response_text = "❌ Неизвестная команда. Используйте /help для списка команд."
                    send_telegram_message(chat_id, response_text)

        elif 'callback_query' in update:
            callback = update['callback_query']
            data = callback.get('data', '')
            user = callback.get('from', {})
            logger.info(f"Callback from {user.get('username', 'unknown')}: {data}")

            # Ответ на callback (чтобы убрать "часики" в Telegram)
            callback_id = callback['id']
            answer_url = f"https://api.telegram.org/bot{BOT_TOKEN}/answerCallbackQuery"
            requests.post(answer_url, json={"callback_query_id": callback_id})

        return 'ok'

    except Exception as e:
        logger.error(f"Webhook error: {e}", exc_info=True)
        return 'error', 500
if __name__ == '__main__':
    app.run(debug=True)