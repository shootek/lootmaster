-- Katalog przedmiotów. Ekwipunek trzyma tylko odwołania do tych wierszy.
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('BRON', 'ZBROJA', 'HELM', 'AKCESORIUM', 'MIKSTURA', 'MATERIAL')),
    rarity TEXT NOT NULL CHECK (rarity IN ('ZWYKLY', 'NIEZWYKLY', 'RZADKI', 'EPICKI', 'LEGENDARNY')),
    price INTEGER NOT NULL CHECK (price >= 0),
    strength_bonus INTEGER NOT NULL DEFAULT 0,
    agility_bonus INTEGER NOT NULL DEFAULT 0,
    endurance_bonus INTEGER NOT NULL DEFAULT 0,
    heal_value INTEGER NOT NULL DEFAULT 0 CHECK (heal_value >= 0),
    in_shop INTEGER NOT NULL DEFAULT 1 CHECK (in_shop IN (0, 1))
);

CREATE TABLE IF NOT EXISTS characters (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    class_name TEXT NOT NULL CHECK (class_name IN ('WOJOWNIK', 'LOWCA', 'WIEDZMIN')),
    level INTEGER NOT NULL DEFAULT 1 CHECK (level >= 1),
    experience INTEGER NOT NULL DEFAULT 0 CHECK (experience >= 0),
    gold INTEGER NOT NULL DEFAULT 100 CHECK (gold >= 0),
    strength INTEGER NOT NULL CHECK (strength >= 0),
    agility INTEGER NOT NULL CHECK (agility >= 0),
    endurance INTEGER NOT NULL CHECK (endurance >= 0),
    max_health INTEGER NOT NULL CHECK (max_health > 0),
    current_health INTEGER NOT NULL CHECK (current_health >= 0 AND current_health <= max_health),
    unspent_points INTEGER NOT NULL DEFAULT 0 CHECK (unspent_points >= 0),
    equipped_weapon_id INTEGER REFERENCES items(id) ON DELETE SET NULL,
    equipped_armor_id INTEGER REFERENCES items(id) ON DELETE SET NULL,
    equipped_helmet_id INTEGER REFERENCES items(id) ON DELETE SET NULL,
    equipped_accessory_id INTEGER REFERENCES items(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory (
    id INTEGER PRIMARY KEY,
    character_id INTEGER NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES items(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    UNIQUE (character_id, item_id)
);

CREATE TABLE IF NOT EXISTS quests (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    difficulty INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 10),
    required_level INTEGER NOT NULL CHECK (required_level >= 1),
    gold_reward INTEGER NOT NULL CHECK (gold_reward >= 0),
    xp_reward INTEGER NOT NULL CHECK (xp_reward >= 0)
);

CREATE TABLE IF NOT EXISTS expedition_history (
    id INTEGER PRIMARY KEY,
    character_id INTEGER NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    quest_id INTEGER NOT NULL REFERENCES quests(id),
    success INTEGER NOT NULL CHECK (success IN (0, 1)),
    gold_gained INTEGER NOT NULL DEFAULT 0 CHECK (gold_gained >= 0),
    xp_gained INTEGER NOT NULL DEFAULT 0 CHECK (xp_gained >= 0),
    health_lost INTEGER NOT NULL DEFAULT 0 CHECK (health_lost >= 0),
    item_reward_id INTEGER REFERENCES items(id) ON DELETE SET NULL,
    success_chance INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transaction_history (
    id INTEGER PRIMARY KEY,
    character_id INTEGER NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES items(id),
    transaction_type TEXT NOT NULL CHECK (transaction_type IN ('KUPNO', 'SPRZEDAZ')),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0),
    total_price INTEGER NOT NULL CHECK (total_price >= 0),
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_inventory_character ON inventory(character_id);
CREATE INDEX IF NOT EXISTS idx_inventory_item ON inventory(item_id);
CREATE INDEX IF NOT EXISTS idx_expedition_character ON expedition_history(character_id);
CREATE INDEX IF NOT EXISTS idx_transaction_character ON transaction_history(character_id);
CREATE TABLE IF NOT EXISTS achievements (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS character_achievements (
    character_id INTEGER NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    achievement_id INTEGER NOT NULL REFERENCES achievements(id),
    unlocked_at TEXT NOT NULL,
    PRIMARY KEY (character_id, achievement_id)
);

CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);
CREATE INDEX IF NOT EXISTS idx_items_shop ON items(in_shop);
CREATE INDEX IF NOT EXISTS idx_achievement_character ON character_achievements(character_id);
