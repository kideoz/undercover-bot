
import logging
from typing import Dict
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackContext
from telegram.constants import ParseMode, ChatType

from .game import UndercoverGame,Role,GamePhase, WordManager
from .keyboards import (get_join_keyboard,get_main_menu_keyboard,get_player_count_keyboard,
                        get_manual_setup_keyboard, get_elimination_keyboard,
                        get_confirmation_keyboard,format_game_status)
logger = logging.getLogger(__name__)
active_games: Dict[int,UndercoverGame]={}
word_manager = WordManager()

async def start_command(update:Update,context: ContextTypes.DEFAULT_TYPE):
    if update.message.chat.type =='private':
        await update.message.reply_text(
            '👋 Привет! Я бот для игры в Undercover! \n\n'
            'Добавьте меня в групповой чат и используйте команду /newgame '
            'чтобы начать игру! \n\n'
            'Используйте /help, чтобы увидеть все команды.'
        )
    else:
        await update.message.reply_text(
            '🎮 Бот для игры в Undercover готов к работе!\n\n'
            'Используйте /newgame, чтобы начать новую игру.',
            reply_markup=get_join_keyboard()
        )
async def new_game_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id in active_games:
        game = active_games[chat_id]
        if game.phase != GamePhase.FINISHED:
            await update.message.reply_text(
                'В этом чате уже есть активная игра!\n'
                'Используйте /cancel чтобы отменить ее.'
            )
            return
    user = update.effective_user
    try:
        chat_member = await context.bot.get_chat_member(chat_id,user.id)
        if chat_member.status not in ['creator','administrator']:
            await update.message.reply_text('❌ Только администраторы чата могут начинать игру!')
            return
    except Exception as e:
        logger.error(f'Ошибка проверки прав: {e}')
        await update.message.reply_text('❌ Ошибка проверки прав администратора!')
        return
    game = UndercoverGame(chat_id,user.id)
    active_games[chat_id] = game
    await update.message.reply_text(
        f'🎮 <b>Новая игра Undercover начата!</b>\n\n'
        f'Администратор: {user.first_name}\n'
        f'Фаза: Регистрация игроков\n\n'
        f'<b>Важно:</b> Игроки не узнают свои роли во время игры!\n'
        f'Роли раскрываются только выбывшим игрокам.\n\n'
        f'Нажмите кнопку ниже, чтобы присоединиться:',
        parse_mode=ParseMode.HTML,
        reply_markup=get_join_keyboard()
    )
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
    <b>🎮 Undercover Bot - Помощь</b>
    
    <b>Основные команды:</b>
    /start - Запустить бота
    /newgame - Начать новую игру (админы)
    /status - Статус игры
    /rules - Правила игры
    /help - Эта справка
    /cancel - Отменить игру
    /endgame - Завершить игру
    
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
    await update.message.reply_text(help_text,parse_mode=ParseMode.HTML)
async def rules_command(update: Update, context:ContextTypes.DEFAULT_TYPE):
    rules_text = """
    <b>📚 Правила игры Undercover</b>
    
    <b>Подготовка:</b>
1. Админ создает игру
2. Игроки присоединяются
3. Бот случайно распределяет роли:
   • Мирные жители (одинаковое слово)
   • Undercover (другое слово)
   • Mr. White (не знает слова)

<b>Ход игры:</b>
1. Каждый игрок получает свое слово в ЛС (кроме Mr. White)
2. Игроки НЕ знают свои роли
3. Игроки обсуждают, пытаясь понять, у кого какое слово
4. Админ запускает голосование
5. Игроки обсуждают и приходят к консенсусу
6. Админ выбирает игрока на выбывание

<b>При выбывании:</b>
• Всем раскрывается ТОЛЬКО роль игрока
• НЕ раскрывается его слово
• Если выбыл Mr. White - он пытается угадать слово

<b>Победа:</b>
• Все Undercover и Mr. White выбыли → побеждают мирные
• Все мирные выбыли → побеждают Undercover
• Mr. White угадал слово → побеждает только он

<b>В конце игры:</b>
• Раскрываются все роли
• Раскрываются оба слова
• Показывается, у кого какое слово было
"""
    await update.message.reply_text(rules_text,parse_mode=ParseMode.HTML)

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in active_games:
        await update.message.reply_text('❌ В этом чате нет активной игры!')
        return
    game = active_games[chat_id]
    status_text = format_game_status(game)
    await update.message.reply_text(status_text,parse_mode=ParseMode.HTML)
async def cancel_command(update:Update,context:ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in active_games:
        await update.message.reply_text('❌ В этом чате нет активной игры!')
        return
    user = update.effective_user
    game = active_games[chat_id]
    if game.admin_id != user.id:
        try:
            chat_member = await context.bot.get_chat_member(chat_id,user.id)
            if chat_member.status not in ['creator','administrator']:
                await update.message.reply_text('❌ Только администратор может отменить игру!')
                return
        except Exception:
            await update.message.reply_text('❌ Только администротор может отменить игру!')
            return
    del active_games[chat_id]
    await update.message.reply_text('❌ <b>Игра отменена!</b>\n\n'
                                    'Используйте /newgame чтобы начать новую игру.',
                                    parse_mode=ParseMode.HTML)

async def join_game_callback(update: Update,context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id

    if chat_id not in active_games:
        await query.edit_message_text('❌ Нет активной игры')
        return
    game = active_games[chat_id]
    if game.phase != GamePhase.REGISTRATION:
        await query.answer('❌ Регистрация завершена!', show_alert=True)
        return
    user = update.effective_user
    success = game.join_player(user.id,user.username or '', user.first_name)

    if success:
        status_text = format_game_status(game)
        await query.edit_message_text(
            status_text, parse_mode=ParseMode.HTML,
            reply_markup=get_join_keyboard()
        )
        await context.bot.send_message(
        chat_id,
        f'✅ {user.first_name} присоединился!\n'
        f'Всего игроков: {len(game.players)}',
        parse_mode=ParseMode.HTML
         )
    else:
        await query.answer('⚠️ Вы уже в игре!', show_alert=True)

async def start_game_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    user = update.effective_user
    if chat_id not in active_games:
        await query.edit_message_text('❌ Нет активной игры!')
        return
    game = active_games[chat_id]
    if game.admin_id != user.id:
        await query.answer('❌ Только администратор может начинать игру!', show_alert=True)
        return
    if len(game.players)<3:
        await query.answer('❌ Нужно минимум 3 игрока!', show_alert=True)
        return
    await query.edit_message_text(
        '⚙️ <b>Настройка игры</b>\n\n'
        f'Игроков: {len(game.players)}\n\n'
        'Выберите вариант автоматической настройки или настройки вручную:',
        parse_mode=ParseMode.HTML, reply_markup=get_player_count_keyboard()
    )
async def auto_setup_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    chat_id = update.effective_chat.id
    data = query.data
    if chat_id not in active_games:
        await query.edit_message_text('❌ Нет активной игры')
        return
    game = active_games[chat_id]
    if data.startswith('auto_setup_'):
        try:
            target_count = int(data.split('_')[2])
            total_players = len(game.players)
            if total_players>=target_count:
                game.adjust_roles_to_players()
                await query.edit_message_text(
                    f'✅ <b>Роли настроены автоматически!</b>\n\n'
                    f'📊 <b>Распраделение:</b>\n'
                    f'• Мирные жители: {game.civilians_count} 😇\n'
                    f'• Undercover: {game.undercover_count} 🕵️\n'
                    f'• Mr. White: {"✅" if game.has_mr_white else "❌"} 🤍\n\n'
                    f"Нажмите 'Начать игру' для раздачи ролей и слов.",
                    parse_mode=ParseMode.HTML,
                    reply_markup=get_manual_setup_keyboard(game)
                )
            else:
                await query.answer(f'❌ Нужно {target_count} игроков!', show_alert=True)
        except ValueError:
            await query.answer('❌ Ошибка!',show_alert=True)
    elif data =='manual_setup':
        await query.edit_message_text(
            '⚙️<b>Ручная настройка ролей</b>\n\n'
            f'Игроков: {len(game.players)}\n'
            'Используйте кнопки для настройки',
            parse_mode=ParseMode.HTML,
            reply_markup=get_manual_setup_keyboard(game)
        )
async def manual_setup_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    data = query.data
    if chat_id not in active_games:
        await query.edit_message_text('❌ Нет активной игры!')
        return
    game = active_games[chat_id]
    total_players = len(game.players)
    if data == 'increase_civilians':
        if game.civilians_count + game.undercover_count + (1 if game.has_mr_white else 0) < total_players:
            game.civilians_count+=1
    elif data == 'decrease_civilians' and game.civilians_count>1:
        game.civilians_count-=1
    elif data == 'increase_undercover':
        if game.civilians_count + game.undercover_count + (1 if game.has_mr_white else 0)<total_players:
            game.undercover_count+=1
    elif data == 'decrease_undercover' and game.undercover_count > 1:
        game.undercover_count -=1
    elif data == 'toggle_mr_white':
        game.has_mr_white = not game.has_mr_white
    elif data =='auto_balance':
        game.adjust_roles_to_players()
    await query.edit_message_text(
        '⚙️ <b>Ручная настройка ролей</b>\n\n'
        f'Игроков: {len(game.players)}\n'
        'Используйте кнопки для настройки:',
        parse_mode=ParseMode.HTML,
        reply_markup=get_manual_setup_keyboard(game)
    )
async def confirm_start_callback(update: Update,context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    if chat_id not in active_games:
        await query.edit_message_text('❌ Нет активной игры!')
        return
    game = active_games[chat_id]
    try:
        civilian_word, undercover_word = word_manager.get_random_word_pair()
    except ValueError as e:
        await query.answer(f'Ошибка: {e}',show_alert=True)
        return
    success = game.assign_roles_and_words(civilian_word,undercover_word)
    if not success:
        await query.answer('❌ Не удалось распределить роли!', show_alert=True)
        return
    for player in game.players.values():
        try:
            if player.role == Role.MR_WHITE:
                message = (
                    f'🎮 <b>Игра Undercover началась!</b>\n\n'
                    f'<b>Вы - Mr.White! 🤍</b>\n\n'
                    f'🔍 <b>Вы не знаете слово!</b>\n\n'
                    f'Ваша задача - угадать слово <b>Мирных жителей</b>\n'
                    f'Если вас исключат - у вас будет шанс угадать слово и победить в игре!'
                )
            else:
                message = (
                    f'🎮 <b>Игра Undercover началась!</b>\n\n'
                    f'🔒<b>Вы не знаете свою роль!</b>\n\n'
                    f'<b>Ваше слово:</b> <code>{player.word}</code>\n\n'
                    f'Ваша роль раскроется только если вас искоючат!'
                )
            await context.bot.send_message(
                player.user_id, message,
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            logger.error(f'Не удалось отправить сообщение игроку {player.user_id}: {e}')
    await query.edit_message_text(
        f'🎉 <b>Игра началась!</b>\n\n'
        f'Когда будете готовы - администратор запустит голосование\n'
        f'Роли раскрываются только выбывшим игрокам', parse_mode=ParseMode.HTML
        )
    try:
        await context.bot.send_message(
            game.admin_id,
            'Когда игроки будут готовы к голосованию, нажмите:',
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton('🗳️ Начать голосование', callback_data='start_voting')
                ]])
            )
    except Exception as e:
        logger.error(f'Не удалось отправить админу: {e}')

async def start_voting_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    if chat_id not in active_games:
        await query.edit_message_text('❌ Нет активной игры')
        return
    game = active_games[chat_id]
    alive_players = [p for p in game.players.values() if p.is_alive]
    if len(alive_players)<2:
        await query.answer('❌ Недастаточно живых игроков для голосования!',show_alert=True)
        winner = game.check_winner()
        if winner:
            await  announce_winner(chat_id,game,winner,context)
        else:
            logger.error(f'Игра {chat_id}: {len(alive_players)} живых игроков, но нет победителя!')
            await query.edit_message_text(
                '⚠️ <b>Ошибка в игре!</b>\n\n'
                f'Живых игроков {len(alive_players)}\n'
                'Игра завершена',parse_mode=ParseMode.HTML
            )
            await announce_winner(chat_id,game,'admin_ended',context)
        return
    success = game.start_voting()
    if not success:
        await query.answer('❌ Нельзя начать голосование сейчас!', show_alert=True)
        return
    await context.bot.send_message(chat_id,
                                   '🗳️ <b>Начинается голосование!</b>\n\n'
                                   'Обсуждайте и выбирайте того, кто выбывает.\n'
                                   'Администратор выбирает игрока на выбывание.',
                                   parse_mode=ParseMode.HTML)
    try:
        await context.bot.send_message(game.admin_id,
                                       '👑 <b>Выберите игрока на выбывание:</b>',
                                       parse_mode=ParseMode.HTML,
                                       reply_markup=get_elimination_keyboard(game))
        await query.answer('✅ Голосование начато, show_alert=True')
    except Exception as e:
        logger.error(f'Не удалось отправить админу: {e}')
        await query.answer('❌ Ошибка!', show_alert=True)
async  def elimination_callback(update: Update,context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    data = query.data
    if chat_id not in active_games:
        await query.edit_message_text('❌ Нет активной игры!')
        return
    game = active_games[chat_id]
    if data == 'skip_voting':
        game.end_voting()
        await query.edit_message_text(
        '⏭ <b>Голосование пропущено.</b>\n\n'
            'Продолжайте голосование.',
        parse_mode=ParseMode.HTML
        )
        return
    if data == 'end_game_confirm':
        await query.edit_message_text(
            '⚠️ <b>Завершить игру?</b>\n\n'
            'Это действие нельзя отменить.',
            parse_mode=ParseMode.HTML,
            reply_markup=get_confirmation_keyboard('end_game')
        )
        return
    if data.startswith('eliminate_'):
        try:
            user_id = int(data.split('_')[1])
            if user_id not in game.players:
                await query.answer('❌ Игрок не найден!', show_alert=True)
                return
            player = game.players[user_id]
            await query.edit_message_text(
                f'⚠️<b>Подтвердите выбывание</b>\n\n'
                f'Игрок: <b>{player.first_name}</b>\n\n'
                f'<b>Внимание:</b> После выбывания роль игрока будет раскрыта всем!',
                parse_mode=ParseMode.HTML,
                reply_markup=get_confirmation_keyboard('eliminate',user_id)
            )
        except ValueError:
            await query.answer('❌ Ошибка!', show_alert=True)

async def confirm_elimination_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    data = query.data
    if chat_id not in active_games:
        await query.edit_message_text('❌ Нет активной игры!')
        return
    game = active_games[chat_id]
    if data.startswith('confirm_eliminate_'):
        try:
            user_id = int(data.split('_')[2])
            if user_id not in game.players:
                await query.answer('❌ Игрок не найден!',show_alert=True)
                return
            player = game.players[user_id]
            if not player.is_alive:
                await query.answer('❌ Этот игрок уже выбыл', show_alert=True)
                return
            if game.phase != GamePhase.VOTING:
                await query.answer('❌ Сейчас не фаза голосования!',show_alert=True)
                return
            eliminated_info = game.eliminate_player(user_id)
            if not eliminated_info:
                await query.answer('❌ Не удалось исключить!', show_alert=True)
                return
            player_name = eliminated_info['first_name']
            role = eliminated_info['role']

            elimination_text = f'💀 <b>{player_name} выбывает из игры!</b>\n\n'
            if role == Role.CIVILIAN:
                elimination_text += f'<b>Роль:</b> Мирный житель 😇\n'
            elif role == Role.UNDERCOVER:
                elimination_text += f'<b>Роль:</b> Undercover 🕵️\n'
            elif role == Role.MR_WHITE:
                elimination_text += f'<b>Роль:</b>Mr. White 🤍\n'
                elimination_text +=f'<b>У Mr. White будет одна попытка угадать слово Мирных жителей</b>'
            await context.bot.send_message(chat_id, elimination_text, parse_mode=ParseMode.HTML)
            try:
                player = game.players[user_id]
                personal_msg = f'<b>Вы выбыли!</b>\n\n'
                personal_msg +=f'<b>Ваша роль:</b> {role.value}\n'
                if role == Role.MR_WHITE:
                    personal_msg += f'<b>Попробуй угадать слово мирных жителей!</b>\n'
                    personal_msg += f'Напиши слово в ответ на это сообщение.'
                await context.bot.send_message(user_id,personal_msg,parse_mode=ParseMode.HTML)
                if role == Role.MR_WHITE:
                    context.user_data.pop('waiting_mrwhite',None)
                    context.user_data.pop('game_chat_id',None)
                    context.user_data.pop('mr_white_id',None)

                    context.user_data['waiting_mrwhite']=True
                    context.user_data['game_chat_id']=chat_id
                    context.user_data['mrwhite_id']=user_id
                    context.user_data['attempt_timestamp']=update.callback_query.message.date.timestamp()
            except Exception as e:
                logger.error(f'Не удалось отправить сообщение выбывшему: {e}')
            winner = game.check_winner()
            if winner:
                await announce_winner(chat_id,game,winner,context)
            else:
                game.end_voting()
                await query.edit_message_text(
                    '✅ <b>Игрок исключен!</b>\n\n'
                    'Роль раскрыта всем участникам.\n'
                    'Продолжайте обсуждение и готовьтесь к следующему голосованию,',
                    parse_mode=ParseMode.HTML,reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton('🗳️ Следующее голосование', callback_data='start_voting')]])
                )
        except ValueError:
            await query.answer('❌ Ошибка!', show_alert=True)
    elif data == 'confirm_end_game':
        await announce_winner(chat_id,game,'admin_ended',context)

async def handle_mrwhite_guess(update: Update,context:ContextTypes.DEFAULT_TYPE):
    if update.message.chat.type != ChatType.PRIVATE:
        return
    if not context.user_data.get('waiting_mrwhite'):
        return
    user_id = update.effective_user.id
    expected_mrwhite_id = context.user_data.get('mrwhite_id')
    if user_id!=expected_mrwhite_id:
        logger.warning(f'Попытка угадать слово от не-Mr. White:  {user_id} (ожидался: {expected_mrwhite_id})')
        await update.message.reply_text(
            '❌ Вы не Mr. White или уже использовали свою попытку!', parse_mode=ParseMode.HTML
        )
        return
    attempt_timestamp = context.user_data.get('attempt_timestamp')
    if attempt_timestamp:
        from time import time
        if time() - attempt_timestamp>300:
            logger.warning(f'Время на угадывание истекло для Mr. White: {user_id}')
            await update.message.reply_text(
                '⏰ Время на угадывание истекло!', parse_mode=ParseMode.HTML
            )
            context.user_data.pop('waiting_mrwhite',None)
            context.user_data.pop('game_chat_id',None)
            context.user_data.pop('mrwhite_id',None)
            context.user_data.pop('attempt_timestamp',None)
            return
    chat_id = context.user_data.get('game_chat_id')
    if not chat_id or chat_id not in active_games:
        context.user_data.pop('waiting_mrwhite', None)
        context.user_data.pop('game_chat_id', None)
        context.user_data.pop('mrwhite_id', None)
        context.user_data.pop('attempt_timestamp', None)
        return
    game = active_games[chat_id]
    guessed_word = update.message.text.strip()

    is_correct = game.mr_white_guess_word(guessed_word)
    result_text = f'🎭 <b>Mr. White пытается угадать слово мирных жителей!</b>\n\n'
    if is_correct:
        result_text +='✅ <b>Mr. White угадал слово!</b>\n\n'
        result_text +='🎉 <b>Побеждает MR. White!</b>'
    else:
        result_text +='❌ <b>Mr. White НЕ угадал слово!</b>\n\n'
        result_text +='Игра продолжается.'
    await  context.bot.send_message(chat_id,result_text,parse_mode=ParseMode.HTML)

    context.user_data.pop('waiting_mrwhite', None)
    context.user_data.pop('game_chat_id', None)
    context.user_data.pop('mrwhite_id', None)
    context.user_data.pop('attempt_timestamp', None)

    game.reset_mr_white_guess_state()

    winner = game.check_winner()
    if winner:
        await announce_winner(chat_id,game,winner,context)
    else:
        if game.phase == GamePhase.PLAYING:
            game.end_voting()
        try:
            await context.bot.send_message(
                game.admin_id,
                '🎭 <b>Mr. White не угадал слово!</b>\n\n'
                'Игра продолжается.\n'
                'Когда будете готовы, переходите к следующему голосованию:', parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[
                        InlineKeyboardButton("🗳️ Следующее голосование", callback_data="start_voting")
                    ]])
            )
        except Exception as e:
            logger.error(f'Не удалось отправить админу: {e}')


async def announce_winner(chat_id:int,game:UndercoverGame,winner:str,context:ContextTypes.DEFAULT_TYPE):
    if winner == 'civilians':
        winner_text = '🎉 <b>Побеждают Мирные Жители!</b>\n\n'
    elif winner == 'undercover':
        winner_text = '🎉 <b>Побеждают UNDERCOVER!</b>\n\n'
    elif winner == 'mr_white_alone':
        winner_text = '🎭 <b>Побеждает Mr. White!</b>'
    elif winner == 'admin_ended':
        winner_text = '🏁 <b>Игра завершена администратором</b>'
    else:
        winner_text = 'Игра завершена'
    await context.bot.send_message(chat_id,winner_text,parse_mode=ParseMode.HTML)
    game.phase = GamePhase.FINISHED
    active_games.pop(chat_id,None)
    await context.bot.send_message(chat_id,'Хотите сыграть еще раз? Используйте /newgame', reply_markup=get_join_keyboard()
                                   )
