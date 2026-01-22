import os
import logging
from dotenv import load_dotenv
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler,filters
from bot.handlers import (start_command,new_game_command,help_command,rules_command,
                          status_command,cancel_command,join_game_callback,start_game_callback,
                          start_voting_callback,auto_setup_callback,manual_setup_callback,confirm_start_callback,
                          elimination_callback, confirm_elimination_callback, handle_mrwhite_guess)

load_dotenv()
logging.basicConfig(
format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def main():
    token = os.getenv('BOT_TOKEN')
    if not token:
        logger.error("Не задан BOT_TOKEN в переменных окружения!")
        return
    application = Application.builder().token(token).build()

    application.add_handler(CommandHandler('start',start_command))
    application.add_handler(CommandHandler('help',help_command))
    application.add_handler(CommandHandler('newgame',new_game_command))
    application.add_handler(CommandHandler('rules',rules_command))
    application.add_handler(CommandHandler('status',status_command))
    application.add_handler(CommandHandler('cancel',cancel_command))

    application.add_handler(CallbackQueryHandler(join_game_callback,pattern ="^join_game$"))
    application.add_handler(CallbackQueryHandler(start_game_callback,pattern ="^start_game$"))
    application.add_handler(CallbackQueryHandler(start_voting_callback,pattern = "^start_voting$"))
    application.add_handler(CallbackQueryHandler(auto_setup_callback,pattern="^auto_setup"))
    application.add_handler(CallbackQueryHandler(manual_setup_callback,pattern="^(increase|decrease|toggle|auto_balance|info)"))
    application.add_handler(CallbackQueryHandler(manual_setup_callback,pattern='^(back_to|manual_setup|game_settings)'))
    application.add_handler(CallbackQueryHandler(confirm_start_callback, pattern="^confirm_start$"))
    application.add_handler(CallbackQueryHandler(elimination_callback, pattern="^(eliminate|skip|end_game)"))
    application.add_handler(CallbackQueryHandler(confirm_elimination_callback, pattern="^confirm_"))

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,
                                           handle_mrwhite_guess))
    logger.info('Бот запущен...')
    application.run_polling(allowed_updates=['messages','callback_query'])

if __name__ == '__main__':
    main()