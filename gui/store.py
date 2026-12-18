"""Model widoku postaci: migawka profilu i powiadamianie o różnicach.

Widoki nie odpytują kontrolera każdy z osobna. Po każdej akcji
``refresh()`` pobiera profil raz, porównuje z poprzednią migawką
i przekazuje subskrybentom tylko zbiór zmienionych pól. Dzięki temu
panel stanu przerysowuje wyłącznie te etykiety i paski, które się zmieniły.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass

from bootstrap import Controllers
from models.character import CharacterProfile


@dataclass(frozen=True)
class Snapshot:
    exists: bool = False
    name: str = ""
    class_label: str = ""
    level: int = 0
    current_health: int = 0
    max_health: int = 0
    xp_into_level: int = 0
    xp_for_next: int = 0
    gold: int = 0
    unspent_points: int = 0
    strength: int = 0
    agility: int = 0
    endurance: int = 0
    effective_strength: int = 0
    effective_agility: int = 0
    effective_endurance: int = 0
    weapon: str = "brak"
    armor: str = "brak"
    helmet: str = "brak"
    accessory: str = "brak"

    @classmethod
    def of(cls, profile: CharacterProfile | None) -> "Snapshot":
        if profile is None:
            return cls()
        c = profile.character
        return cls(
            exists=True,
            name=c.name,
            class_label=c.class_label,
            level=c.level,
            current_health=c.current_health,
            max_health=c.max_health,
            xp_into_level=profile.xp_into_level,
            xp_for_next=profile.xp_for_next,
            gold=c.gold,
            unspent_points=c.unspent_points,
            strength=c.strength,
            agility=c.agility,
            endurance=c.endurance,
            effective_strength=profile.effective_strength,
            effective_agility=profile.effective_agility,
            effective_endurance=profile.effective_endurance,
            weapon=profile.weapon.name if profile.weapon else "brak",
            armor=profile.armor.name if profile.armor else "brak",
            helmet=profile.helmet.name if profile.helmet else "brak",
            accessory=profile.accessory.name if profile.accessory else "brak",
        )


Listener = Callable[[Snapshot, Snapshot, frozenset[str]], None]


class GameStore:
    """Jedno źródło stanu postaci dla wszystkich widoków."""

    def __init__(self, controllers: Controllers) -> None:
        self.controllers = controllers
        self.snapshot = Snapshot()
        self.profile: CharacterProfile | None = None
        self._listeners: list[Listener] = []

    def subscribe(self, listener: Listener) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener) if listener in self._listeners else None

    def refresh(self) -> frozenset[str]:
        """Pobiera profil, liczy różnicę i powiadamia. Zwraca zmienione pola."""
        self.profile = self.controllers.character.profile()
        new = Snapshot.of(self.profile)
        old = self.snapshot
        old_d, new_d = asdict(old), asdict(new)
        changed = frozenset(k for k in new_d if old_d[k] != new_d[k])
        self.snapshot = new
        if changed:
            for listener in list(self._listeners):
                listener(old, new, changed)
        return changed

    def character_id(self) -> int | None:
        character = self.profile.character if self.profile else None
        if character is None:
            active = self.controllers.character.active()
            return active.id if active else None
        return character.id
