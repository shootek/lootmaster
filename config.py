"""Ścieżki i stałe zasad LootMaster.

Reguły rozgrywki opisane tymi stałymi są też wyjaśnione w README.
Trzymamy je poza usługami, żeby dało się je znaleźć w jednym miejscu.
"""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "lootmaster.db"
LOG_PATH = ROOT_DIR / "logs" / "lootmaster.log"

STARTING_GOLD = 100
STARTING_LEVEL = 1
STARTING_EXPERIENCE = 0
MAX_LEVEL = 50
MAX_NAME_LENGTH = 24

# Koszt awansu z poziomu L na L+1 to L * 100 XP (poziom 2 = 100, poziom 3 = 200, ...).
XP_STEP_MULTIPLIER = 100

# Cena sprzedaży to połowa ceny katalogowej, zaokrąglona w dół.
SELL_PRICE_DIVISOR = 2

# P = 50 + 3 * zręczność + 2 * siła + wytrzymałość // 3 - 10 * trudność, zakres 5–95.
# Zręczność waży najwięcej przy szansie, siła trochę mniej, wytrzymałość najmniej,
# bo wytrzymałość dokłada zdrowie i zmniejsza rany.
MIN_SUCCESS_CHANCE = 5
MAX_SUCCESS_CHANCE = 95
ENDURANCE_CHANCE_DIVISOR = 3

# Utrata zdrowia przy porażce: max(5, trudność * 15 - wytrzymałość), nie poniżej zera.
FAILURE_DAMAGE_PER_DIFFICULTY = 15
MIN_FAILURE_DAMAGE = 5

# Awans daje punkty rozwoju i niewielki przyrost zdrowia. Resztę gracz rozdziela sam.
POINTS_PER_LEVEL = 2
LEVEL_HP = 6
HP_PER_ENDURANCE_POINT = 5
HP_PER_GEAR_ENDURANCE = 3

# Szansa dodatkowego łupu po udanej wyprawie.
DROP_CHANCE_PERCENT = 20

# Odpoczynek leczy połowę maksymalnego zdrowia, bez przekraczania limitu.
REST_HEAL_RATIO = 0.5

STARTER_POTION_NAME = "Mikstura leczenia"
