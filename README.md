# Filtr firm

## Nazwa kursu

Testowanie i Jakość Oprogramowania

## Autor

Piotr Mól

## Temat projektu

Filtr kwalifikacji nowo zarejestrowanych firm z rejestrów CEIDG i KRS

## Opis projektu

Projekt jest wydzielonym fragmentem pracy inżynierskiej „Projekt i implementacja agentowego systemu
weryfikacji klientów biznesowych z wykorzystaniem danych z rejestru CEIDG oraz dużych modeli
językowych”. Obejmuje deterministyczny filtr wstępny, który na podstawie profilu oferty użytkownika
wybiera z bazy firmy warte dalszej analizy.

Profil określa:

- kody PKD 2025 (dowolny poziom: dział `62`, grupa, klasa lub podklasa `6210B`),
- województwa,
- formy prawne,
- wiek firmy w dniach (od, do),
- czy uwzględniać firmy, które jeszcze nie rozpoczęły działalności.

Najważniejsze reguły:

- kody PKD są dopasowywane prefiksowo w obie strony, ponieważ CEIDG podaje zawsze podklasę, a KRS
  często tylko dział (firma z kodem `46` pasuje do profilu `4611Z` i odwrotnie),
- województwa są porównywane bez względu na wielkość liter (KRS zapisuje je wielkimi literami),
- firma z datą rozpoczęcia w przyszłości jest odrzucana, chyba że profil na to pozwala,
- filtr zwraca wszystkie powody odrzucenia, a nie tylko pierwszy.

Ta sama reguła istnieje w dwóch postaciach: jako funkcja w Pythonie oceniająca jedną firmę oraz jako
zapytanie SQL wybierające firmy z bazy. Obie muszą dawać ten sam wynik.

Baza zawiera 300 fikcyjnych firm generowanych deterministycznie. Prawdziwe dane z rejestrów nie są
używane, ponieważ nazwa jednoosobowej działalności w CEIDG to imię i nazwisko osoby.

## Interfejs użytkownika

Strona główna (`/`) ma trzy części:

- **Profil klienta**: kody PKD, województwa, formy prawne, wiek firmy w dniach, data odniesienia
  i zgoda na firmy przed rozpoczęciem działalności,
- **Pasujące firmy**: tabela firm z bazy spełniających profil, z liczbą wyników i stronicowaniem
  po 20 pozycji,
- **Ocena pojedynczej firmy**: formularz z danymi jednej firmy i werdykt wraz z listą powodów
  odrzucenia.

Niepoprawne kody PKD i zakres wieku są wykrywane jeszcze przed wysłaniem zapytania.

## Uruchomienie projektu

Wymagany Docker z Docker Compose.

```bash
docker compose up --build
```

Interfejs użytkownika działa pod adresem `http://localhost:8000`, a interaktywna dokumentacja API
pod `http://localhost:8000/docs`. Przy pierwszym uruchomieniu baza jest wypełniana przykładowymi danymi.

## Testy

Testy napisano w konwencji AAA (Arrange, Act, Assert): każdy test ma trzy oznaczone sekcje.

Uruchomienie (wymagany uv, a dla testów integracyjnych działający Docker):

```bash
uv sync
uv run pytest                    # wszystkie testy
uv run pytest tests/unit         # tylko jednostkowe
uv run pytest tests/integration  # tylko integracyjne
```

### Testy jednostkowe

Sprawdzają czystą logikę domeny, bez bazy danych i bez HTTP. Katalog [tests/unit](tests/unit).

| Plik | Co sprawdza |
|---|---|
| [test_pkd.py](tests/unit/test_pkd.py) | Normalizację kodów PKD, odrzucanie błędnych kodów, dopasowanie prefiksowe w obie strony (dział `46` z KRS pasuje do podklasy `4611Z`), pusty profil i firmę bez kodów |
| [test_criteria.py](tests/unit/test_criteria.py) | Walidację profilu: normalizację województw i kodów, nieznane województwo, odwrócony i spoza zakresu wiek, nieznane pole, poprawność zakresu dat i rozmiaru strony w filtrze |
| [test_prefilter.py](tests/unit/test_prefilter.py) | Werdykt dla jednej firmy: zbieranie wszystkich powodów odrzucenia, wielkość liter w województwie, brak regionu, start w przyszłości, granice wieku (włącznie), brak daty oraz zamianę profilu na zakres dat zapytania |

### Testy integracyjne

Uruchamiają prawdziwy PostgreSQL 18 w kontenerze (testcontainers) z tymi samymi ustawieniami
co `docker-compose.yml`, a API wywołują przez klienta httpx. Katalog [tests/integration](tests/integration).

| Plik | Co sprawdza |
|---|---|
| [test_repository.py](tests/integration/test_repository.py) | Zapytania SQL: kolejność wyników, dopasowanie PKD w obie strony, województwa bez względu na wielkość liter, firmy bez daty, puste numery telefonów, stronicowanie oraz zgodność zapytania SQL z regułą w Pythonie na 300 przykładowych firmach dla pięciu profili |
| [test_api.py](tests/integration/test_api.py) | Endpointy: stan usługi, strona główna, ocena firmy z powodami po polsku, błędny kod PKD (422), podgląd profilu, domyślna data odniesienia, ukrywanie danych kontaktowych, filtr rejestru, błędny zakres dat i za duża strona |

## Dokumentacja API

| Metoda | Ścieżka | Opis |
|---|---|---|
| GET | `/` | Interfejs użytkownika |
| GET | `/health` | Stan usługi |
| GET | `/companies` | Lista firm z bazy według filtrów: `source`, `pkd`, `voivodeship`, `legal_form`, `start_from`, `start_to`, `has_phone`, `has_email`, `limit` (1-500), `offset` |
| POST | `/qualification/evaluate` | Ocena jednej firmy względem profilu: wynik i lista powodów odrzucenia |
| POST | `/qualification/preview` | Firmy z bazy spełniające profil |

Przykład oceny firmy:

```json
POST /qualification/evaluate
{
  "company": {
    "name": "Handel Hurtowy 001 sp. z o.o.",
    "source": "krs",
    "legal_form": "sp_zoo",
    "voivodeship": "MAŁOPOLSKIE",
    "pkd_main": "46",
    "event_date": "2026-11-01"
  },
  "criteria": {
    "pkd": ["4611Z"],
    "voivodeship": ["małopolskie"],
    "age_to_days": 90
  },
  "reference_date": "2026-10-01"
}
```

Odpowiedź:

```json
{ "passed": false, "reasons": ["firma jeszcze nie rozpoczęła działalności"] }
```

## Przypadki testowe dla testera manualnego

Warunek wstępny dla wszystkich przypadków: aplikacja uruchomiona poleceniem
`docker compose up --build` na pustej bazie (300 przykładowych firm), strona `http://localhost:8000`
otwarta w przeglądarce. O ile krok nie mówi inaczej, w polu „Data odniesienia” ustaw 01.10.2026.

| ID | Tytuł | Kroki | Oczekiwany wynik |
|---|---|---|---|
| TC01 | Otwarcie strony głównej | 1. Otwórz `http://localhost:8000`. | Widoczne są sekcje „Profil klienta”, „Pasujące firmy” i „Ocena pojedynczej firmy”. Pole „Data odniesienia” zawiera dzisiejszą datę. Lista 16 województw i 10 form prawnych. |
| TC02 | Pusty profil | 1. Nie zaznaczaj żadnego kryterium. 2. Kliknij „Pokaż pasujące firmy”. | Komunikat „Znaleziono 289 firm.”, tabela z 20 firmami, pod tabelą „Strona 1 z 15”, przycisk „Poprzednia strona” nieaktywny. |
| TC03 | Stronicowanie wyników | 1. Wykonaj TC02. 2. Kliknij „Następna strona”. 3. Kliknij „Poprzednia strona”. | Po kroku 2 widać „Strona 2 z 15” i inne firmy niż na stronie 1. Po kroku 3 widać ponownie „Strona 1 z 15”. |
| TC04 | Profil z branżą i województwem | 1. Wpisz `46` w „Kody PKD”. 2. Zaznacz „małopolskie”. 3. Kliknij „Pokaż pasujące firmy”. | Komunikat „Znaleziono 10 firm.”. Każda firma ma województwo „małopolskie” i co najmniej jeden kod PKD zaczynający się od `46` albo równy `46`. Brak paska stron. |
| TC05 | Firmy przed rozpoczęciem działalności | 1. Zaznacz „Uwzględnij firmy, które jeszcze nie rozpoczęły działalności”. 2. Kliknij „Pokaż pasujące firmy”. | Komunikat „Znaleziono 300 firm.”. Na początku listy są firmy z datą rozpoczęcia późniejszą niż 01.10.2026. |
| TC06 | Profil bez wyników | 1. Wpisz `01` w „Kody PKD”. 2. Kliknij „Pokaż pasujące firmy”. | Komunikat „Żadna firma w bazie nie spełnia profilu.”, tabela ukryta. |
| TC07 | Błędny kod PKD | 1. Wpisz `62, abc` w „Kody PKD”. 2. Kliknij „Pokaż pasujące firmy”. | Czerwony komunikat „Nieprawidłowy kod PKD: ABC. Przykłady poprawnych: 62, 621, 6210, 6210B.”. Wyniki się nie zmieniają. |
| TC08 | Odwrócony zakres wieku | 1. Wpisz 200 w „Wiek firmy od (dni)” i 100 w „Wiek firmy do (dni)”. 2. Kliknij „Pokaż pasujące firmy”. | Czerwony komunikat „Wiek „od” nie może być większy niż wiek „do”.”. |
| TC09 | Wiek poza zakresem | 1. Wpisz 4000 w „Wiek firmy do (dni)”. 2. Kliknij „Pokaż pasujące firmy”. | Czerwony komunikat „Wiek firmy musi być liczbą całkowitą od 0 do 3650 dni.”. |
| TC10 | Ocena firmy spełniającej profil | 1. Wpisz `62` w „Kody PKD” i zaznacz „małopolskie”. 2. W sekcji oceny wpisz nazwę „Test”, wybierz województwo „małopolskie”, główny kod PKD `6210B`, datę rozpoczęcia 01.09.2026. 3. Kliknij „Oceń firmę”. | Zielony komunikat „Firma spełnia profil klienta.” bez listy powodów. |
| TC11 | Ocena firmy z kilkoma powodami odrzucenia | 1. Wpisz `62` w „Kody PKD”, zaznacz „małopolskie” i formę „Spółka z o.o.”. 2. W sekcji oceny wpisz nazwę „Test”, forma „Jednoosobowa działalność gospodarcza”, województwo „pomorskie”, kod `4711Z`. 3. Kliknij „Oceń firmę”. | Czerwony komunikat „Firma nie spełnia profilu klienta. Powody:” i trzy powody: „inna branża niż w profilu”, „inne województwo niż w profilu”, „inna forma prawna niż w profilu”. |
| TC12 | Ocena firmy bez nazwy | 1. Zostaw puste pole „Nazwa firmy”. 2. Kliknij „Oceń firmę”. | Czerwony komunikat „Podaj nazwę firmy.”, brak werdyktu. |

## Technologie użyte w projekcie

- Python 3.12, FastAPI, Pydantic 2
- SQLAlchemy 2 (asyncio) z asyncpg
- PostgreSQL 18
- Docker Compose
- HTML, CSS i JavaScript bez frameworka (interfejs użytkownika)
- uv (zarządzanie zależnościami), ruff (lint i formatowanie)
- pytest, pytest-asyncio, httpx, testcontainers (testy)
