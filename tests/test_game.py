import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.game import UndercoverGame, Role

def test_game_initialization():
    """Тест инициализации игры"""
    game = UndercoverGame(chat_id=123, admin_id=456)
    assert game.chat_id == 123
    assert game.admin_id == 456
    assert len(game.players) == 0
    assert game.phase.value == "регистрация"

def test_player_join():
    """Тест добавления игрока"""
    game = UndercoverGame(chat_id=123, admin_id=456)
    success = game.join_player(111, "test_user", "Test User")
    assert success == True
    assert len(game.players) == 1
    assert 111 in game.players