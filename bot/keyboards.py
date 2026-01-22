

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from .game import UndercoverGame,WordManager

def get_join_keyboard():
    keyboard = [[InlineKeyboardButton("🎮 Присоединиться к игре",callback_data='join_game')]]
    return InlineKeyboardMarkup(keyboard)
def get_main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("🎮 Начать игру",callback_data='start_game')],
        [InlineKeyboardButton('👥 Участники',callback_data='show_players')],
        [InlineKeyboardButton('⚙️ Настройки',callback_data='game_settings')],
        [InlineKeyboardButton('❌ Отменить игру', callback_data='cancel_game')]
    ]
    return InlineKeyboardMarkup(keyboard)
def get_player_count_keyboard():
    keyboard=[]
    for i in range(4,13,2):
        keyboard.append([InlineKeyboardButton(f'{i} игроков', callback_data=f'auto_setup_{i}')])
    keyboard.append([InlineKeyboardButton('⚙️ Ручная настройка', callback_data='manual_setup')])
    keyboard.append([InlineKeyboardButton('🔙 Назад',callback_data='back_to_menu')])
    return InlineKeyboardMarkup(keyboard)
def get_manual_setup_keyboard(game:UndercoverGame):
    total_players = len(game.players)
    current_roles = game.civilians_count +game.undercover_count +(1 if game.has_mr_white else 0)
    civilians_text = f'😇 Мирные: {game.undercover_count}'
    undercover_text = f'🕵️ Undercover: {game.undercover_count}'
    mr_white_text = f"🤍 Mr. White: {'✅' if game.has_mr_white else '❌'}"

    keyboard = [
        [
        InlineKeyboardButton('➕', callback_data='increase_civilians'),
        InlineKeyboardButton(civilians_text,callback_data='info_civilians'),
        InlineKeyboardButton('➖',callback_data='decrease_civilians')
         ],
        [
        InlineKeyboardButton('➕', callback_data='increase_undercover'),
        InlineKeyboardButton(undercover_text, callback_data='info_civilians'),
        InlineKeyboardButton('➖', callback_data='decrease_undercover')
        ],
        [
            InlineKeyboardButton('🤍',callback_data='toggle_mr_white'),
            InlineKeyboardButton(mr_white_text, callback_data='info_mrwhite'),
            InlineKeyboardButton('⚖️ Автобаланс',callback_data='auto_balance')
        ],
        [
            InlineKeyboardButton('🎮 Начать игру',callback_data='confirm_start'),
            InlineKeyboardButton('🔙 Назад',callback_data='back_to_setup')
        ]

    ]
    info_row = [InlineKeyboardButton(
        f'📊 Игроков: {total_players} | Ролей: {current_roles}', callback_data='info_total'
    )]
    keyboard.insert(0, info_row)
    return InlineKeyboardMarkup(keyboard)
def get_elimination_keyboard(game:UndercoverGame):
    keyboard = []
    alive_players = [p for p in game.players.values() if p.is_alive]

    for i in range(0,len(alive_players),2):
        row = []
        for player in alive_players[i:i+2]:
            button_text = f'👤 {player.first_name}'
            row.append(InlineKeyboardButton(button_text, callback_data=f'eliminate_{player.user_id}'))
        keyboard.append(row)

    keyboard.append([
        InlineKeyboardButton('⏭ Пропустить голосование',callback_data='skip_voting'),
        InlineKeyboardButton('🏁 Завершить игру', callback_data='end_game_confirm')
        ])
    return InlineKeyboardMarkup(keyboard)
def get_confirmation_keyboard(action:str, target_id:int=None):
    if target_id is not None:
        action_data = f'{action}_{target_id}'
    else:
        action_data = action
    keyboard = [
        [
        InlineKeyboardButton('✅ Подтвердить', callback_data=f'confirm_{action_data}'),
        InlineKeyboardButton('❌ Отмена',callback_data=f'cancel_{action_data}')
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def format_game_status(game: UndercoverGame)-> str:
    state = game.get_game_state()
    emoji_map ={
        'регистрация': "📝",
        'игра': '🎮',
        'голосование':'🗳️',
        'завершена':'🏁'}
    phase_emoji = emoji_map.get(game.phase.value,'❓')
    text = f'<b>🎮 Игра Undercover</b>\n\n'
    text +=f'<b>Фаза:</b> {phase_emoji} {game.phase.value.capitalize()}\n'
    text +=f"<b>Игроков:</b> {state['total_players']} 👥\n"

    if game.phase.value !='регистрация':
        text += f"<b>Живых:</b> {state['alive_players']} ❤️\n"
        text += f"<b>Выбывших:</b> {state['dead_players']} 💀\n"

    if game.players:
        text += f'\n<b>Участники:</b>\n'
        for i, player in enumerate(game.players.values(),1):
            status_emoji = '❤️' if player.is_alive else '💀'
            if game.phase.value =='регистрация':
                text += f'{i}. {player.first_name} {status_emoji}\n'
            else:
                if player.is_alive:
                    text += f'{i}. {player.first_name} {status_emoji}\n'
                else:
                    role_emoji = '❓'
                    if player.role:
                        if player.role.value=='Мирный житель':
                            role_emoji='😇'
                        elif player.role.value =='Undercover':
                            role_emoji='🕵️'
                        elif player.role.value == 'Mr.White':
                            role_emoji = '🤍'
                    text += f'{i}. {player.first_name} {role_emoji} {status_emoji} (выбыл)\n'
    return text

