# Twórcy:
Damian Zdrodowski
Mateusz Rzodkiewicz


# LootMaster

LootMaster to tekstowa gra RPG napisana w Pythonie, utrzymana w klimacie dark fantasy. Gracz tworzy własną postać łowcy potworów, rozwija jej umiejętności, kupuje wyposażenie i wykonuje różne zlecenia.


## Technologie

- Python 3.11 lub nowszy (sprawdzone na 3.14)
- [Textual](https://textual.textualize.io/) — interfejs tekstowy, nawigacja klawiaturą
- SQLite przez bibliotekę `sqlite3`
- pytest
- biblioteka standardowa: `dataclasses`, `pathlib`, `datetime`, `random`, `logging`, `json`



## Architektura

Obowiązuje MVC rozszerzone o usługi i repozytoria.

```mermaid
flowchart LR
    View["Widok Textual"] --> Controller["Kontroler"]
    Controller --> Service["Usługa"]
    Service --> Repository["Repozytorium"]
    Repository --> SQLite["SQLite"]
```

| Warstwa | Katalog | Odpowiedzialność |
| --- | --- | --- |
| Model | `models/` | Postać, przedmiot, ekwipunek, zlecenie, wynik wyprawy, osiągnięcie. Bez SQL i bez interfejsu. |
| Widok | `views/` | Ekrany Textual. Pokazują dane i odbierają klawisze. Nie liczą zasad gry. |
| Kontroler | `controllers/` | Zamienia działanie użytkownika na wywołanie usługi i komunikat po polsku. |
| Usługa | `services/` | Zasady: awans, punkty, sklep, mikstura, szansa wyprawy, osiągnięcia, walidacja. |
| Repozytorium | `repositories/` | Jedyna warstwa, która wykonuje SQL. |
| Baza | `database/` | Połączenie, schemat, migracja, dane startowe. |

Składanie tych warstw jest w `bootstrap.py`.


### Klasy startowe

| Klasa | Siła | Zręczność | Wytrzymałość | Zdrowie |
| --- | --- | --- | --- | --- |
| Wojownik | 12 | 7 | 12 | 120 |
| Łowca | 8 | 13 | 9 | 90 |
| Wiedźmin | 10 | 10 | 10 | 100 |

### Zlecenia

| Zlecenie | Trudność | Poziom | Złoto | XP |
| --- | --- | --- | --- | --- |
| Szczury w piwnicy | 1 | 1 | 30 | 25 |
| Ghul na cmentarzu | 2 | 2 | 70 | 50 |
| Bestia z mokradeł | 3 | 3 | 120 | 80 |
| Upiór starego zamku | 4 | 4 | 180 | 120 |
| Demon z przeklętej puszczy | 5 | 5 | 250 | 180 |

## Baza danych

Plik: `data/lootmaster.db`. Katalog powstaje przy pierwszym uruchomieniu. Każde połączenie włącza `PRAGMA foreign_keys = ON` i tryb WAL.

```mermaid
erDiagram
    CHARACTERS ||--o{ INVENTORY : posiada
    ITEMS ||--o{ INVENTORY : "jest w sakwie"
    CHARACTERS }o--o| ITEMS : "zalozona bron"
    CHARACTERS }o--o| ITEMS : "zalozona zbroja"
    CHARACTERS }o--o| ITEMS : "zalozony helm"
    CHARACTERS }o--o| ITEMS : "zalozone akcesorium"
    CHARACTERS ||--o{ EXPEDITION_HISTORY : "wraca z wyprawy"
    QUESTS ||--o{ EXPEDITION_HISTORY : "jest celem"
    ITEMS ||--o{ EXPEDITION_HISTORY : "moze byc lupem"
    CHARACTERS ||--o{ TRANSACTION_HISTORY : handluje
    ITEMS ||--o{ TRANSACTION_HISTORY : "jest towarem"
    CHARACTERS ||--o{ CHARACTER_ACHIEVEMENTS : odblokowuje
    ACHIEVEMENTS ||--o{ CHARACTER_ACHIEVEMENTS : "ma warunek"
```

| Tabela | Znaczenie |
| --- | --- |
| `characters` | Jedna aktywna postać, statystyki bazowe, złoto, punkty, cztery sloty ekwipunku. |
| `items` | Katalog. Nazwa jest unikalna. Kategoria i rzadkość mają ograniczenie CHECK. |
| `inventory` | Para postać–przedmiot i ilość. Ilość większa od zera. |
| `quests` | Zlecenia. |
| `expedition_history` | Wyniki wypraw. |
| `transaction_history` | Kupno i sprzedaż. |
| `achievements` | Katalog osiągnięć. |
| `character_achievements` | Która postać odblokowała które osiągnięcie. |

Klucze obce wiążą ekwipunek, historię i osiągnięcia z postacią. Usunięcie postaci kasuje jej sakwę, historię i odblokowania (`ON DELETE CASCADE`). Indeksy obejmują postać w ekwipunku, wyprawach, transakcjach i osiągnięciach oraz kategorię i ofertę sklepu. Zapytania są parametryzowane. Połączenie jest zamykane po każdej operacji.

Schemat jest w `database/schema.sql`. `database/migrate.py` dopina starszą bazę: dodaje kolumny punktów i nowych slotów, a gdy CHECK przedmiotów nie zna hełmów ani rzadkości „niezwykły”, przebudowuje katalog z zachowaniem identyfikatorów. Seed dopisuje brakujące przedmioty i osiągnięcia po nazwie albo kodzie. Istniejącej postaci nie nadpisuje.

## Instalacja

W katalogu projektu:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Uruchomienie

```powershell
python main.py
```

Sterowanie:

- góra i dół — wybór przycisku albo wiersza; na końcu listy fokus schodzi dalej
- lewo i prawo — to samo między przyciskami; w filtrach zmiana wartości; w sklepie i historii zmiana zakładki
- Enter — zatwierdzenie podświetlonego przycisku
- Escape — powrót (w menu głównym także zapis)

## Wersja graficzna

```powershell
python main_gui.py
```

Wersja graficzna używa Tkintera z biblioteki standardowej, więc nie wymaga dodatkowych pakietów. Nie korzysta z obrazków: paski, przyciski, okna i animacje są rysowane w samym Tk.

### Co się zmieniło

Zmieniła się wyłącznie warstwa widoku. Katalogi `models/`, `services/`, `repositories/`, `controllers/`, `database/` oraz pliki `bootstrap.py` i `config.py` są identyczne z wersją tekstową. Widok tekstowy (`views/`, `main.py`) też został bez zmian, więc obie wersje działają na tej samej bazie i tych samych kontrolerach.

```mermaid
flowchart LR
    TUI["views/ (Textual)"] --> Controller["Kontroler"]
    GUI["gui/ (Tkinter)"] --> Controller
    Controller --> Service["Usługa"]
    Service --> Repository["Repozytorium"]
    Repository --> SQLite["SQLite"]
```

| Plik | Odpowiedzialność |
| --- | --- |
| `main_gui.py` | Punkt startowy. Woła ten sam `build_context()` co `main.py`. |
| `gui/app.py` | Okno, stos ekranów, przejścia, globalne klawisze, pasek stanu, stopka ze skrótami. |
| `gui/store.py` | Model widoku: migawka profilu postaci i lista zmienionych pól po każdej akcji. |
| `gui/anim.py` | Wspólny zegar animacji (~60 klatek/s), funkcje wygładzania, mieszanie kolorów. |
| `gui/widgets.py` | Przycisk, pasek, licznik, przełącznik, tabela z odświeżaniem różnicowym. |
| `gui/status_panel.py` | Pasek postaci: zdrowie, doświadczenie, złoto, punkty, ekwipunek. |
| `gui/dialogs.py` | Potwierdzenie, szczegóły przedmiotu, wynik wyprawy z animowanym rzutem. |
| `gui/toast.py` | Powiadomienia wsuwane w rogu okna. |
| `gui/screens/` | Ekrany odpowiadające ekranom z `views/`. |

### Odświeżanie tylko zmienionych elementów

- `GameStore.refresh()` po każdej akcji pobiera profil raz, porównuje go z poprzednią migawką i przekazuje subskrybentom zbiór zmienionych pól. Pasek stanu i karta postaci aktualizują tylko te etykiety i paski.
- `Table.set_rows()` porównuje wiersze po kluczu: dodaje nowe, usuwa zniknięte, zmienia tylko wiersze o innych wartościach i przesuwa je, gdy zmieni się kolejność. Zaznaczenie zostaje na swoim miejscu.
- Kontrolki (`AnimatedBar.set`, `CountLabel.set_value`, `WrapLabel.set_text`) nic nie robią, gdy wartość się nie zmieniła.
- Ekrany na stosie nie są budowane od nowa. Po powrocie odświeżają dane, ale w oknie zmienia się tylko to, co faktycznie jest inne.

### Animacje

Przejścia między ekranami (wsuwanie), okna wjeżdżające na przyciemnione tło, płynne podświetlanie przycisków, paski zdrowia ze „śladem rany”, doliczanie złota i punktów, błysk zmienionych wierszy tabeli, awans z pulsującą plakietką poziomu, rzut kośćmi na pasku szansy w wyniku wyprawy, oddychający tytuł i powiadomienia wsuwane z boku.

### Sterowanie

- Mysz: klik wybiera i zatwierdza, dwuklik na wierszu tabeli wykonuje jej główną akcję, a najechanie podświetla przycisk.
- Tab, Shift+Tab i strzałki przenoszą fokus. Na krańcu listy strzałka przechodzi do przycisków, tak jak w wersji tekstowej.
- ← i → zmieniają filtr w ekwipunku, zakładkę w sklepie i historii oraz klasę przy tworzeniu postaci.
- Enter i spacja zatwierdzają, a Escape wraca albo zamyka okno.
- Skróty bieżącego ekranu są pokazane w stopce: 1–9 i F1 w menu, S/Z/W i O na karcie postaci, E/Z/U/D w ekwipunku.

### Testy

`tests/test_gui.py` przechodzi przez interfejs graficzny: tworzy postać, kupuje przedmiot, wyrusza na wyprawę i otwiera każdy ekran. Sprawdza też, że tabela zmienia tylko różniące się wiersze, a model widoku nie zgłasza zmian, gdy nic się nie zmieniło.
