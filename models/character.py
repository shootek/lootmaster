"""Postać łowcy oraz dane klas i progu doświadczenia."""

from __future__ import annotations

from dataclasses import dataclass

from config import MAX_LEVEL, XP_STEP_MULTIPLIER
from models.item import Item


@dataclass(frozen=True)
class ClassPreset:
    """Wartości startowe klasy. Dalszy rozwój idzie z punktów, nie z ukrytego przyrostu."""

    code: str
    label: str
    description: str
    strength: int
    agility: int
    endurance: int
    max_health: int


CLASS_WARRIOR = "WOJOWNIK"
CLASS_HUNTER = "LOWCA"
CLASS_WITCHER = "WIEDZMIN"

CLASS_PRESETS: dict[str, ClassPreset] = {
    CLASS_WARRIOR: ClassPreset(
        code=CLASS_WARRIOR,
        label="Wojownik",
        description="Frontowa stal i wytrzymałość. Najlepszy tam, gdzie cios musi dojść.",
        strength=12,
        agility=7,
        endurance=12,
        max_health=120,
    ),
    CLASS_HUNTER: ClassPreset(
        code=CLASS_HUNTER,
        label="Łowca",
        description="Zręczność i celne oko. Unika ciosu zamiast go przyjmować.",
        strength=8,
        agility=13,
        endurance=9,
        max_health=90,
    ),
    CLASS_WITCHER: ClassPreset(
        code=CLASS_WITCHER,
        label="Wiedźmin",
        description="Równowaga stali i instynktu. Nie specjalista — ocalały.",
        strength=10,
        agility=10,
        endurance=10,
        max_health=100,
    ),
}


def cumulative_xp_for_level(level: int) -> int:
    """Łączne doświadczenie potrzebne, aby osiągnąć dany poziom.

    Przejście z poziomu L na L+1 kosztuje ``L * 100`` XP:
    poziom 2 wymaga 100 XP, poziom 3 kolejnych 200 XP, poziom 4 kolejnych 300 XP.
    Suma do poziomu L wynosi ``100 * (L - 1) * L / 2``.
    """
    if level <= 1:
        return 0
    return XP_STEP_MULTIPLIER * (level - 1) * level // 2


def xp_to_advance(level: int) -> int:
    """Ile XP brakuje od progu bieżącego poziomu do następnego."""
    if level >= MAX_LEVEL:
        return 0
    return cumulative_xp_for_level(level + 1) - cumulative_xp_for_level(level)


@dataclass
class Character:
    id: int | None
    name: str
    class_name: str
    level: int
    experience: int
    gold: int
    strength: int
    agility: int
    endurance: int
    max_health: int
    current_health: int
    unspent_points: int
    equipped_weapon_id: int | None
    equipped_armor_id: int | None
    equipped_helmet_id: int | None
    equipped_accessory_id: int | None
    created_at: str

    def equipped_item_ids(self) -> set[int]:
        return {
            item_id
            for item_id in (
                self.equipped_weapon_id,
                self.equipped_armor_id,
                self.equipped_helmet_id,
                self.equipped_accessory_id,
            )
            if item_id is not None
        }

    @property
    def class_label(self) -> str:
        preset = CLASS_PRESETS.get(self.class_name)
        return preset.label if preset else self.class_name

    @property
    def alive(self) -> bool:
        return self.current_health > 0


@dataclass
class CharacterProfile:
    """Postać razem ze statystykami po doliczeniu założonego ekwipunku."""

    character: Character
    effective_strength: int
    effective_agility: int
    effective_endurance: int
    weapon: Item | None
    armor: Item | None
    helmet: Item | None
    accessory: Item | None
    xp_into_level: int
    xp_for_next: int
