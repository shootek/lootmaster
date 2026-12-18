"""Przykładowy katalog przedmiotów i zleceń. Nie rusza zapisanej postaci."""

from __future__ import annotations

from database.connection import Database
from models.item import Item, ItemCategory, ItemRarity
from models.quest import Quest
from repositories.achievement_repository import AchievementRepository
from repositories.item_repository import ItemRepository
from repositories.quest_repository import QuestRepository

ITEMS: tuple[Item, ...] = (
    Item(None, "Zardzewiały miecz", "Stary, ale nadal tnie.", ItemCategory.WEAPON, ItemRarity.COMMON, 40, strength_bonus=2),
    Item(None, "Miecz łowcy", "Prosta broń ludzi, którzy wracają z lasu.", ItemCategory.WEAPON, ItemRarity.RARE, 120, strength_bonus=4),
    Item(None, "Srebrny miecz", "Srebro przeciw temu, co nie jest człowiekiem.", ItemCategory.WEAPON, ItemRarity.EPIC, 280, strength_bonus=6, agility_bonus=1),
    Item(None, "Ostrze zmierzchu", "Klinga pije resztki światła.", ItemCategory.WEAPON, ItemRarity.LEGENDARY, 600, strength_bonus=8, agility_bonus=2),
    Item(None, "Krótki łuk", "Na szczury i na to, co jeszcze nie widzi łowcy.", ItemCategory.WEAPON, ItemRarity.COMMON, 35, agility_bonus=2),
    Item(None, "Łuk z jesionu", "Cięciwa śpiewa cicho.", ItemCategory.WEAPON, ItemRarity.RARE, 110, agility_bonus=5),
    Item(None, "Kusza kościana", "Bełt z kości nie pyta o imię.", ItemCategory.WEAPON, ItemRarity.EPIC, 260, strength_bonus=1, agility_bonus=6),
    Item(None, "Skórzana kurta", "Lepiej niż goła skóra.", ItemCategory.ARMOR, ItemRarity.COMMON, 45, endurance_bonus=2),
    Item(None, "Kolczuga", "Ciężka, uczciwa stal.", ItemCategory.ARMOR, ItemRarity.RARE, 150, strength_bonus=1, endurance_bonus=4),
    Item(None, "Płaszcz łowcy", "Nie pancerz rycerza. Okrycie kogoś, kto musi umieć uciec.", ItemCategory.ARMOR, ItemRarity.EPIC, 300, agility_bonus=2, endurance_bonus=3),
    Item(None, "Pancerz czarnej stali", "Noc skuta w płyty.", ItemCategory.ARMOR, ItemRarity.LEGENDARY, 680, strength_bonus=2, endurance_bonus=6),
    Item(None, "Mikstura leczenia", "Gęsty wywar na płytkie rany.", ItemCategory.POTION, ItemRarity.COMMON, 25, heal_value=30),
    Item(None, "Mocna mikstura", "Pali w gardle i zamyka głębsze cięcia.", ItemCategory.POTION, ItemRarity.RARE, 60, heal_value=60),
    Item(None, "Eliksir kruczej krwi", "Ciemny, gorzki. Stawia na nogi nawet po złym spotkaniu.", ItemCategory.POTION, ItemRarity.EPIC, 120, heal_value=100),
    Item(None, "Kieł ghula", "Żółty i wyszczerbiony. Skup skupuje takie bez pytań.", ItemCategory.MATERIAL, ItemRarity.COMMON, 15, in_shop=False),
    Item(None, "Serce bestii", "Wciąż ciepłe, gdy je wyjmujesz.", ItemCategory.MATERIAL, ItemRarity.RARE, 45, in_shop=False),
    Item(None, "Esencja upiora", "Słoik z mgłą, która nie chce osiąść.", ItemCategory.MATERIAL, ItemRarity.EPIC, 90, in_shop=False),
    Item(None, "Róg demona", "Ciężki i ciepły, jakby coś w nim jeszcze żyło.", ItemCategory.MATERIAL, ItemRarity.LEGENDARY, 200, in_shop=False),
    Item(None, "Tasak karczmarza", "Szerokie ostrze od kogoś, kto częściej rąbał mięso niż potwory.", ItemCategory.WEAPON, ItemRarity.UNCOMMON, 75, strength_bonus=3),
    Item(None, "Skórzany kaptur", "Skrywa twarz przed deszczem i przed świadkami.", ItemCategory.HELMET, ItemRarity.COMMON, 28, endurance_bonus=1),
    Item(None, "Kapalin wartownika", "Prosty hełm z bram miejskich.", ItemCategory.HELMET, ItemRarity.UNCOMMON, 80, endurance_bonus=2),
    Item(None, "Maska z popiołu", "Popiół wsiąkł w skórę i już nie schodzi.", ItemCategory.HELMET, ItemRarity.RARE, 140, agility_bonus=1, endurance_bonus=1),
    Item(None, "Pierścień siły", "Ciężki, z wygrawerowanym niedźwiedziem.", ItemCategory.ACCESSORY, ItemRarity.COMMON, 36, strength_bonus=1),
    Item(None, "Amulet kruka", "Czarne pióro w srebrze. Oko leci szybciej niż ręka.", ItemCategory.ACCESSORY, ItemRarity.UNCOMMON, 64, agility_bonus=2),
    Item(None, "Pas z ćwiekami", "Trzyma zbroję i dodaje pewności w zwarciu.", ItemCategory.ACCESSORY, ItemRarity.RARE, 110, strength_bonus=1, endurance_bonus=1),
)

ACHIEVEMENTS: tuple[tuple[str, str, str], ...] = (
    ("pierwsza_krew", "Pierwsza krew", "Wracasz z udanego polowania."),
    ("blizna", "Blizna", "Porażka zostawia ślad, ale wracasz żywy."),
    ("kupiec", "Kupiec", "Dobijasz pierwszy targ w karczmie."),
    ("weteran", "Weteran", "Dochodzisz do trzeciego poziomu."),
    ("sakwa", "Pełna sakwa", "Zbierasz co najmniej 250 sztuk złota."),
    ("zbrojownia", "Zbrojownia", "Masz zajęte wszystkie cztery sloty ekwipunku."),
)

QUESTS: tuple[Quest, ...] = (
    Quest(
        None,
        "Szczury w piwnicy",
        "Piwnica karczmy tętni piskiem. Szczury są tłuste i zbyt śmiałe.",
        1,
        1,
        30,
        25,
    ),
    Quest(
        None,
        "Ghul na cmentarzu",
        "Świeże groby rozkopane. Ghul żeruje po zmroku.",
        2,
        2,
        70,
        50,
    ),
    Quest(
        None,
        "Bestia z mokradeł",
        "Mgła nad mokradłem kryje coś, co wciąga myśliwych.",
        3,
        3,
        120,
        80,
    ),
    Quest(
        None,
        "Upiór starego zamku",
        "W pustych salach słychać kroki kogoś, kto umarł dawno.",
        4,
        4,
        180,
        120,
    ),
    Quest(
        None,
        "Demon z przeklętej puszczy",
        "Drzewa rosną krzywo. Mieszkańcy nie wymawiają imienia tego, co tam mieszka.",
        5,
        5,
        250,
        180,
    ),
)


def seed_database(db: Database) -> None:
    """Dopisuje brakujące pozycje katalogu. Zapisanej postaci nie nadpisuje."""
    items = ItemRepository()
    quests = QuestRepository()
    achievements = AchievementRepository()
    with db.transaction() as connection:
        for item in ITEMS:
            if items.get_by_name(connection, item.name) is None:
                items.insert(connection, item)
        if quests.count(connection) == 0:
            for quest in QUESTS:
                quests.insert(connection, quest)
        for code, name, description in ACHIEVEMENTS:
            if not achievements.has_code(connection, code):
                achievements.insert(connection, code, name, description)
