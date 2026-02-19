import csv
import logging
import time
from playwright.sync_api import sync_playwright

# Konfiguracja logowania
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("automation/execution.log"),
        logging.StreamHandler()
    ]
)

CSV_FILE = "automation/data.csv"
URL = "http://127.0.0.1:8000"

def automator():
    try:
        # Wczytanie danych
        with open(CSV_FILE, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            records = list(reader)
            
        logging.info(f"Wczytano {len(records)} rekordów z pliku {CSV_FILE}")

        with sync_playwright() as p:
            # Uruchomienie przeglądarki (headless=False dla podglądu, można zmienić na True)
            browser = p.chromium.launch(headless=False)
            page = browser.new_page()
            
            logging.info(f"Otwieranie strony {URL}")
            page.goto(URL)

            for i, record in enumerate(records):
                logging.info(f"Przetwarzanie rekordu {i+1}/{len(records)}: {record['first_name']} {record['last_name']} (PESEL: {record['pesel']})")
                
                try:
                    # Wypełnianie pól
                    page.fill("#first_name", record['first_name'])
                    if record['middle_name']:
                        page.fill("#middle_name", record['middle_name'])
                    page.fill("#last_name", record['last_name'])
                    if record['maiden_name']:
                        page.fill("#maiden_name", record['maiden_name'])
                    
                    # Data urodzenia - może wymagać specyficznego formatu lub fill
                    page.fill("#birth_date", record['birth_date'])
                    
                    page.fill("#birth_place", record['birth_place'])
                    page.fill("#citizenship", record['citizenship'])
                    page.fill("#pesel", record['pesel'])
                    page.fill("#id_document_number", record['id_document_number'])
                    page.fill("#address_street", record['address_street'])
                    page.fill("#postal_code", record['postal_code'])
                    page.fill("#city", record['city'])
                    page.fill("#voivodeship", record['voivodeship'])
                    page.fill("#phone_number", record['phone_number'])
                    page.fill("#email", record['email'])
                    
                    # Selecty
                    page.select_option("#education", value=record['education'])
                    page.fill("#profession", record['profession'])
                    page.select_option("#occupational_status", value=record['occupational_status'])
                    
                    if record['experience']:
                        page.fill("#experience", record['experience'])
                    if record['motivation']:
                        page.fill("#motivation", record['motivation'])

                    # Kliknięcie Zapisz
                    # Obsługa dialogu alert()
                    page.once("dialog", lambda dialog: dialog.accept())
                    
                    page.click("#btn-save")
                    
                    # Czekamy chwilę na przetworzenie (lub nasłuchujemy response API, ale tutaj wystarczy prosty wait lub weryfikacja)
                    # W wersji produkcyjnej lepiej czekać na konkretny element lub request.
                    # Tutaj założymy, że alert się pojawia i go akceptujemy.
                    
                    # Dla pewności można sprawdzić czy formularz się wyczyścił lub czy licznik wrócił do 0, 
                    # ale skrypt JS w formularzu nie czyścił pól po zapisie w wersji v1 (w kodzie JS 'form.reset()' był zakomentowany).
                    # Musimy więc sami wyczyścić formularz lub odświeżyć stronę.
                    # Odświeżenie jest najbezpieczniejsze dla izolacji rekordów.
                    
                    # Czekamy chwilę, żeby upewnić się że request poszedł
                    # Bardziej elegancko: wait_for_response
                    # with page.expect_response("**/api/participants") as response_info:
                    #     page.click("#btn-save")
                    # response = response_info.value
                    
                    # Ale prościej: refresh po krótkim czasie
                    time.sleep(0.5) 
                    page.reload()
                    
                    logging.info(f"Oczekiwanie na załadowanie formularza...")
                    page.wait_for_selector("#first_name")
                    
                    logging.info(f"Rekord {i+1} zapisany pomyślnie.")
                    
                except Exception as e:
                    logging.error(f"Błąd przy rekordzie {i+1}: {e}")
                    # Screenshot błędu
                    page.screenshot(path=f"automation/error_record_{i+1}.png")
                    # Próba odświeżenia, żeby nie zablokować kolejnych rekordów
                    page.reload()

            browser.close()
            logging.info("Zakończono przetwarzanie wszystkich rekordów.")

    except Exception as e:
        logging.critical(f"Krytyczny błąd automatora: {e}")

if __name__ == "__main__":
    automator()
