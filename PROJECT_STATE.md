# Stan Projektu

**Etap 1: Architektura [ZAKOŃCZONY]**

- [x] Rozpoczęcie prac
- [x] Struktura projektu zdefiniowana
- [x] Technologia wybrana (FastAPI + DuckDB)
- [x] Baza danych zaprojektowana

**Etap 2: Implementacja [ZAKOŃCZONY]**

- [x] Backend: API Endpointy
- [x] Frontend: Formularz HTML
- [x] Frontend: Logika JS

**Etap 3: Testy [ZAKOŃCZONY]**

- [x] Weryfikacja formularza
- [x] Testy API
- [x] Walidacja wymagań biznesowych

**Etap 4: Moduł Automatyzacji [ZAKOŃCZONY]**

- [x] Architektura rozwiązania
- [x] Implementacja bota (Playwright)
- [x] Testy automatyzacji (40 rekordów)

---

### Raport z Etapu 4: Moduł Automatyzacji

**Co działa:**
- Automatyczne generowanie danych testowych (40 unikalnych rekordów z poprawnymi PESEL).
- Skrypt `main.py` wczytuje CSV i wypełnia formularz rekord po rekordzie.
- Obsługa selektorów formularza, selectów i przycisku zapisu.
- Logowanie postępu do pliku `execution.log` i na konsolę.
- Obsługa błędów: zrzut ekranu przy błędzie, próba odświeżenia strony.

**Czego nie robić:**
- Nie uruchamiać wielu instancji skryptu jednocześnie (możliwe konflikty przy bazie SQLite/DuckDB jeśli nie obsługuje współbieżności zapisu dobrze, choć DuckDB ma mechanizmy).
- Nie zmieniać ID pól w formularzu HTML bez aktualizacji `main.py`.

**Logika rozwiązania:**
- Biblioteka: **Playwright for Python**.
- Pętla po wierszach CSV -> Wypełnienie pól -> Kliknięcie Zapisz -> Oczekiwanie -> Reload.
- Pełna separacja od backendu (działanie wyłącznie na warstwie UI).

**Zależności:**
- `playwright`
- `faker` (do generowania danych)

**Kolejne kroki (Suggestion):**
- Dodanie trybu headless (obecnie `headless=False` dla demo).
- Parametryzacja URL i pliku wejściowego z linii komend.

**Etap 5: Wdrożenie VPS [W TRAKCIE]**

- [x] Plan wdrożenia
- [x] Instrukcja wdrożenia (`DEPLOYMENT.md`)
- [ ] Konfiguracja serwera
- [ ] Konfiguracja domeny i SSL

**STAN OBECNY:**
Przygotowano instrukcję wdrożenia. Oczekiwanie na wykonanie kroków na serwerze przez użytkownika.

