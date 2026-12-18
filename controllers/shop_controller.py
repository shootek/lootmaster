"""Akcje sklepu i historia transakcji."""

from __future__ import annotations

from models.history import TransactionRecord
from models.item import Item
from services.exceptions import LootMasterError
from services.shop_service import ShopService, sell_unit_price

from controllers.common import ActionResult


class ShopController:
    def __init__(self, service: ShopService) -> None:
        self.service = service

    def offers(self) -> list[Item]:
        return self.service.list_offers()

    def sell_price(self, item: Item) -> int:
        return sell_unit_price(item.price)

    def buy(self, character_id: int, item_id: int) -> ActionResult:
        try:
            character = self.service.buy(character_id, item_id, 1)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        return ActionResult(True, "Zakup dobity. Przedmiot trafia do sakwy.", character)

    def sell(self, character_id: int, item_id: int) -> ActionResult:
        try:
            character = self.service.sell(character_id, item_id, 1)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        return ActionResult(True, "Handel zamknięty. Złoto dzwoni w sakwie.", character)

    def transactions(self, character_id: int) -> list[TransactionRecord]:
        return self.service.list_transactions(character_id)
