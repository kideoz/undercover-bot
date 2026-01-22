import random
from enum import Enum
from typing import  Dict, List, Optional, Tuple,Any
from dataclasses import dataclass

class Role(Enum):
    CIVILIAN = 'Мирный житель'
    UNDERCOVER = 'Undercover'
    MR_WHITE = 'Mr.White'

class GamePhase(Enum):
    REGISTRATION = 'регистрация'
    PLAYING = 'игра'
    VOTING = 'голосование'
    FINISHED = 'завершена'

@dataclass
class Player:
    user_id: int
    username: Optional[str]
    first_name: str
    role: Optional[Role] = None
    word: Optional[str] = None
    is_alive: bool = True


class UndercoverGame:
    def __init__(self,chat_id: int,admin_id:int):
        self.chat_id = chat_id
        self.admin_id = admin_id
        self.players:Dict[int,Player]={}
        self.phase = GamePhase.REGISTRATION
        self.civilians_word =''
        self.undercover_word =''
        self.civilians_count = 0
        self.undercover_count = 0
        self.has_mr_white = False
        self.is_mr_white_guessed = False
        self.mr_white_guess_attempted = False
        self.waiting_for_mr_white_guess=False
        self.eliminated_players_history: List[Dict]=[]


    def join_player(self,user_id:int, username: str,first_name: str) -> bool:
        if self.phase != GamePhase.REGISTRATION:
            return False
        if user_id in self.players:
            return False
        self.players[user_id] = Player(
            user_id=user_id,
            username=username,
            first_name=first_name,
        )
        return True

    def leave_player(self,user_id:int) -> bool:
        if user_id in self.players and self.phase == GamePhase.REGISTRATION:
            del self.players[user_id]
            return True
        return False
    def set_roles(self,civilians: int, undercover: int, mr_white: bool = True) -> bool:
        if civilians<1:
            return False
        if undercover<1:
            return False
        total_roles = civilians+undercover+(1 if mr_white else 0)
        if total_roles<3:
            return False
        self.civilians_count=civilians
        self.undercover_count=undercover
        self.has_mr_white=mr_white
        return True


    def adjust_roles_to_players(self):
        total_players = len(self.players)
        if total_players<3:
            raise ValueError('Недостаточно игроков для начала игры')
        if total_players<4:
            self.civilians_count = 2
            self.undercover_count = 1

            self.has_mr_white = False
        elif total_players<6:
            self.civilians_count = total_players - 2
            self.undercover_count = 1
            self.has_mr_white = True
        else:
            self.has_mr_white = True
            self.undercover_count = max(1,total_players//4)
            self.civilians_count = total_players - self.undercover_count - 1
            if self.civilians_count < 2:
                self.civilians_count = 2
                self.undercover_count = total_players - 3
                if self.undercover_count<1:
                    self.undercover_count=1
                    self.civilians_count=total_players-2
    def assign_roles_and_words(self,civilian_word: str, undercover_word: str)->bool:
        total_players = len(self.players)
        total_needed = self.civilians_count+self.undercover_count+(1 if self.has_mr_white else 0)
        if total_needed>total_players:
            self.adjust_roles_to_players()
        elif total_needed<total_players:
            self.civilians_count+=(total_players-total_needed)

        self.civilians_word = civilian_word
        self.undercover_word = undercover_word

        player_ids = list(self.players.keys())
        random.shuffle(player_ids)
        roles: List[Role]=[]
        roles.extend([Role.CIVILIAN]*self.civilians_count)
        roles.extend([Role.UNDERCOVER]*self.undercover_count)
        if self.has_mr_white:
            roles.append(Role.MR_WHITE)

        if len(roles) != len(player_ids):
            print(f'Ошибка: roles={len(roles)}, players={len(player_ids)}')
            while len(roles)<len(player_ids):
                roles.append(Role.CIVILIAN)
                self.civilians_count +=1
            while len(roles)>len(player_ids):
                if Role.CIVILIAN in roles:
                    roles.remove(Role.CIVILIAN)
                    self.civilians_count -=1
                elif self.has_mr_white and Role.MR_WHITE in roles:
                    roles.remove(Role.MR_WHITE)
                    self.has_mr_white = False
                elif self.undercover_count>1 and Role.UNDERCOVER in roles:
                    roles.remove(Role.UNDERCOVER)
                    self.undercover_count-=1
            assert len(roles)==len(player_ids), 'Количество ролей не совпадает с количеством игроков'
            random.shuffle(roles)
        for i, player_id in enumerate(player_ids):
            player = self.players[player_id]
            player.role = roles[i]
            if player.role == Role.CIVILIAN:
                player.word = civilian_word
            elif player.role ==Role.UNDERCOVER:
                player.word = undercover_word
            elif player.role == Role.MR_WHITE:
                player.word = None
        self.phase = GamePhase.PLAYING
        return True

    def start_voting(self)->bool:
        if self.phase !=GamePhase.PLAYING:
            return False
        self.phase = GamePhase.VOTING
        return True
    def end_voting(self)->bool:
        if self.phase != GamePhase.VOTING:
            return False
        self.phase = GamePhase.PLAYING
        return True
    def eliminate_player(self,user_id:int)->Optional[Dict]:
        if self.phase != GamePhase.VOTING:
            return None
        if user_id not in self.players:
            return None
        player = self.players[user_id]
        if not player.is_alive:
            return None
        player.is_alive=False

        eliminated_info ={
            'user_id':player.user_id,
            'first_name':player.first_name,
            'role':player.role,
            'is_mr_white':player.role ==Role.MR_WHITE
        }
        self.eliminated_players_history.append(eliminated_info)
        if player.role == Role.MR_WHITE:
            self.waiting_for_mr_white_guess=True
            self.phase = GamePhase.PLAYING
        return eliminated_info
    def mr_white_guess_word(self,guessed_word:str)->bool:
        if not self.waiting_for_mr_white_guess:
            return False
        self.waiting_for_mr_white_guess=False
        self.mr_white_guess_attempted =True
        is_correct = guessed_word.strip().lower()==self.civilians_word.lower()
        self.is_mr_white_guessed=is_correct
        return is_correct
    def check_winner(self)->Optional[str]:
        alive_players = [p for p in self.players.values() if p.is_alive]
        if any(p.role is None for p in self.players.values()):
            return None
        alive_civilians = sum(1 for p in alive_players if p.role==Role.CIVILIAN)
        alive_undercover = sum(1 for p in alive_players if p.role==Role.UNDERCOVER)
        alive_mr_white = sum(1 for p in alive_players if p.role==Role.MR_WHITE)
        if self.mr_white_guess_attempted and self.is_mr_white_guessed:
                return 'mr_white_alone'
        if self.mr_white_guess_attempted and not self.is_mr_white_guessed:
            pass

        if alive_undercover == 0 and alive_mr_white==0:
            return 'civilians'
        if alive_civilians == 0:
            return 'undercover'
        return None
    def should_mr_white_guess(self)->bool:
        return self.waiting_for_mr_white_guess
    def reset_mr_white_guess_state(self):
        self.mr_white_guess_attempted=False
        self.is_mr_white_guessed = False
        self.waiting_for_mr_white_guess=False
    def get_mr_white_player(self)->Optional[Player]:
        for player in self.players.values():
            if player.role == Role.MR_WHITE:
                return player
        return None
    def reveal_all_words_at_end(self)->Dict[str,str]:
        return {
            'civilian_word':self.civilians_word,
            'undercover_word': self.undercover_word
        }


    def get_game_state(self)->Dict[str, Any]:
        alive_players = [p for p in self.players.values() if p.is_alive]
        dead_players = [p for p in self.players.values() if not p.is_alive]
        return {
            'phase': self.phase,
            'total_players': len(self.players),
            'alive_players':len(alive_players),
            'dead_players': len(dead_players),
            'roles setup': {
                'civilians':self.civilians_count,
                'undercover':self.undercover_count,
                'mr_white':self.has_mr_white
            },
            'mr_white_state': {
                'guess_attempted':self.mr_white_guess_attempted,
                'guessed_correctly': self.is_mr_white_guessed,
                'waiting_for_guess': self.waiting_for_mr_white_guess
            }


        }


    def reset(self):
        """Явный сброс игры (без использования __init__)"""
        # Сохраняем chat_id и admin_id
        chat_id = self.chat_id
        admin_id = self.admin_id

        # Сбрасываем все поля
        self.players.clear()
        self.phase = GamePhase.REGISTRATION
        self.civilians_word = ''
        self.undercover_word =''

        self.civilians_count = 0
        self.undercover_count = 0
        self.has_mr_white = False

        self.is_mr_white_guessed = False
        self.mr_white_guess_attempted = False
        self.waiting_for_mr_white_guess = False
        self.eliminated_players_history.clear()

class WordManager:
    def __init__(self,words_file:str='words/words.txt'):
        self.words_file = words_file
        self.word_pairs = self.load_words()
    def load_words(self)->List[Tuple[str,str]]:
        word_pairs = []
        try:
            with open(self.words_file,'r',encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and'|' in line:
                        civilian_word,undercover_word = line.split('|')
                        word_pairs.append((civilian_word.strip(),undercover_word.strip()))
        except FileNotFoundError:
            word_pairs = [
                ("Пицца", "Пирог"),
                ("Футбол", "Баскетбол"),
                ("Кофе", "Чай"),
                ("Книга", "Журнал"),
                ("Солнце", "Луна"),
                ("Море", "Океан"),
                ("Город", "Деревня"),
                ("Зима", "Лето"),
                ("Яблоко", "Груша"),
                ("Собака", "Кошка")
            ]
        return word_pairs
    def get_random_word_pair(self)->Tuple[str,str]:
        if not self.word_pairs:
            raise ValueError('Нет доступных слов')
        return random.choice(self.word_pairs)