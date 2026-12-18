"""Błędy domenowe. Widoki ich nie łapią — robią to kontrolery."""


class LootMasterError(Exception):
    """Bazowy błąd reguł aplikacji."""


class ValidationError(LootMasterError):
    """Dane albo operacja nie spełniają zasad."""


class NotFoundError(LootMasterError):
    """Brak postaci, przedmiotu albo zlecenia."""


class NotEnoughGoldError(LootMasterError):
    """Za mało złota na zakup."""


class ItemNotOwnedError(LootMasterError):
    """Postać nie ma tego przedmiotu."""


class EquippedItemError(LootMasterError):
    """Przedmiot jest założony i nie wolno go sprzedać."""


class InsufficientLevelError(LootMasterError):
    """Poziom postaci jest za niski na zlecenie."""


class CharacterIncapacitatedError(LootMasterError):
    """Postać ma 0 zdrowia i nie może wyruszyć."""
