"""Akcje ekwipunku."""

from __future__ import annotations

from models.inventory import InventoryEntry
from services.exceptions import LootMasterError
from services.inventory_service import InventoryService

from controllers.common import ActionResult


class InventoryController:
    def __init__(self, service: InventoryService) -> None:
        self.service = service

    def list_items(
        self, character_id: int, *, category: str | None = None, sort_by: str = "name"
    ) -> list[InventoryEntry]:
        return self.service.list_items(character_id, category=category, sort_by=sort_by)

    def equip(self, character_id: int, item_id: int) -> ActionResult:
        try:
            self.service.equip(character_id, item_id)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        return ActionResult(True, "Zakładasz sprzęt. Ciężar jest znajomy.")

    def unequip(self, character_id: int, slot: str) -> ActionResult:
        try:
            self.service.unequip(character_id, slot)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        labels = {
            "weapon": "broń",
            "armor": "zbroję",
            "helmet": "hełm",
            "accessory": "akcesorium",
        }
        return ActionResult(True, f"Zdejmujesz {labels.get(slot, 'przedmiot')} i chowasz do sakwy.")

    def use_potion(self, character_id: int, item_id: int) -> ActionResult:
        try:
            healed = self.service.use_potion(character_id, item_id)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        return ActionResult(True, f"Mikstura wraca ci {healed} zdrowia.")
