# Moduł Automatyzacji Formularza

Moduł służy do automatycznego wypełniania formularza uczestnika danymi z pliku CSV.

## Wymagania
- Python 3.10+
- Zainstalowane zależności: `pip install -r requirements.txt`
- Zainstalowane przeglądarki Playwright: `playwright install chromium`

## Struktura
- `data.csv`: Plik wejściowy z danymi (generowany automatycznie).
- `main.py`: Główny skrypt automatyzacji.
- `requirements.txt`: Lista zależności.
- `execution.log`: Logi z przebiegu działania.

## Uruchomienie

### 1. Generowanie Danych (Opcjonalne)
Jeśli chcesz wygenerować nowy zestaw danych (40 rekordów):
```bash
python ../generate_data.py
```
Plik zostanie zapisany jako `automation/data.csv`.

### 2. Uruchomienie Bota
Upewnij się, że serwer aplikacji głównej działa (`python run.py` w katalogu głównym projektu).

Następnie uruchom bota:
```bash
python main.py
```

Bot otworzy przeglądarkę (domyślnie widoczną) i zacznie wypełniać formularz.

## Konfiguracja
W pliku `main.py` można zmienić:
- `URL`: Adres formularza.
- `CSV_FILE`: Ścieżka do pliku danych.
- `headless=False` na `True`: Uruchomienie w tle (bez widocznego okna).
