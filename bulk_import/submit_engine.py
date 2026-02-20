"""
Submit Engine v2 — REST API mode (zamiast Playwright)

ARCHITEKTURA:
- Nie używa Playwright (zbyt wolny, podatny na błędy selectów)
- Bezpośrednie wywołania REST API POST /api/participants na porcie 8010
- asyncio + httpx — równoległe wysyłanie z limitem współbieżności
- Mapowanie wartości CSV → wartości akceptowane przez API
- Licznik progress + status dostępny przez /logs

WYDAJNOŚĆ vs stara wersja:
- Stary Playwright: ~5-10s/rekord (browser overhead + human delays)
- Nowy REST: ~0.2-0.5s/rekord (czysty HTTP) = 10-20x szybciej
"""

import asyncio
import httpx
import csv
import logging
import os
from typing import Dict, List, Any, Optional
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SubmitEngine")

# Shared progress state (thread-safe dla FastAPI background tasks)
PROGRESS_STATE = {
    "running": False,
    "total": 0,
    "done": 0,
    "success": 0,
    "errors": 0,
    "started_at": None,
    "finished_at": None,
    "logs": [],
    "last_name": ""
}

# Mapowanie wartości CSV → wartości akceptowane przez API/bazę
EDUCATION_MAP = {
    "podstawowe": "podstawowe",
    "zasadnicze": "zawodowe",
    "zawodowe": "zawodowe",
    "srednie": "średnie",
    "średnie": "średnie",
    "licencjat": "wyższe licencjat",
    "licencjat/inżynier": "wyższe licencjat",
    "inżynier": "wyższe licencjat",
    "inzynier": "wyższe licencjat",
    "wyższe licencjat": "wyższe licencjat",
    "wyższe (licencjat/inżynier)": "wyższe licencjat",
    "magister": "wyższe magisterskie",
    "magisterskie": "wyższe magisterskie",
    "wyższe magisterskie": "wyższe magisterskie",
    "wyższe (magister)": "wyższe magisterskie",
    "doktor": "wyższe magisterskie",
    "dr": "wyższe magisterskie",
    "profesor": "wyższe magisterskie",
}

STATUS_MAP = {
    "pracujący": "pracujący",
    "pracujacy": "pracujący",
    "bezrobotny": "bezrobotny",
    "student": "student",
    "przedsiębiorca": "przedsiębiorca",
    "przedsiebioraca": "przedsiębiorca",
    "przedsiebiorcy": "przedsiębiorca",
    "przedsiebiorco": "przedsiębiorca",
    "inne": "inne",
}

def reset_progress():
    """Resetuje stan postępu przed nowym importem."""
    PROGRESS_STATE.update({
        "running": False,
        "total": 0,
        "done": 0,
        "success": 0,
        "errors": 0,
        "started_at": None,
        "finished_at": None,
        "logs": [],
        "last_name": ""
    })

def log_entry(message: str, level: str = "info"):
    """Dodaje wpis do logów i wypisuje na konsolę."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    entry = {
        "time": timestamp,
        "level": level,
        "message": message
    }
    PROGRESS_STATE["logs"].append(entry)
    # Keep only last 200 log entries
    if len(PROGRESS_STATE["logs"]) > 200:
        PROGRESS_STATE["logs"] = PROGRESS_STATE["logs"][-200:]
    logger.info(f"[{level.upper()}] {message}")

def normalize_education(raw: str) -> str:
    """Mapuje wartość wykształcenia z CSV na wartość akceptowaną przez API."""
    if not raw:
        return "średnie"
    key = raw.strip().lower()
    return EDUCATION_MAP.get(key, key)

def normalize_status(raw: str) -> str:
    """Mapuje status zawodowy z CSV na wartość akceptowaną przez API."""
    if not raw:
        return "inne"
    key = raw.strip().lower()
    return STATUS_MAP.get(key, key)

def build_payload(row: Dict[str, str], mapping: Dict[str, str]) -> Optional[Dict]:
    """
    Buduje payload JSON dla API na podstawie wiersza CSV i mapowania kolumn.
    Zwraca None jeśli brakuje wymaganych pól.
    """
    payload = {}
    
    for api_field, csv_col in mapping.items():
        if not csv_col or csv_col not in row:
            payload[api_field] = None
            continue
        
        val = row[csv_col].strip() if row[csv_col] else None
        if val == "":
            val = None
        payload[api_field] = val

    # Normalizacja pól select
    if "education" in payload and payload["education"]:
        payload["education"] = normalize_education(payload["education"])
    
    if "occupational_status" in payload and payload["occupational_status"]:
        payload["occupational_status"] = normalize_status(payload["occupational_status"])

    # Walidacja wymaganych pól
    required = ["first_name", "last_name", "birth_date", "birth_place",
                "citizenship", "pesel", "id_document_number", "address_street",
                "postal_code", "city", "voivodeship", "phone_number",
                "email", "education", "profession", "occupational_status"]
    
    missing = [f for f in required if not payload.get(f)]
    if missing:
        return None, f"Brakuje wymaganych pól: {', '.join(missing)}"
    
    return payload, None

async def submit_single(
    client: httpx.AsyncClient,
    payload: Dict,
    target_url: str,
    record_num: int
) -> bool:
    """Wysyła pojedynczy rekord do API. Zwraca True jeśli sukces."""
    try:
        response = await client.post(
            f"{target_url}/api/participants",
            json=payload,
            timeout=30.0
        )
        
        if response.status_code == 200:
            result = response.json()
            PROGRESS_STATE["last_name"] = f"{payload.get('first_name', '')} {payload.get('last_name', '')}"
            log_entry(
                f"✅ Rekord {record_num}: {payload.get('first_name')} {payload.get('last_name')} → ID={result.get('id')}",
                "success"
            )
            return True
        elif response.status_code == 400:
            detail = response.json().get("detail", "Błąd walidacji")
            log_entry(f"⚠️ Rekord {record_num} odrzucony (duplikat lub błąd): {detail}", "warning")
            return False
        else:
            log_entry(f"❌ Rekord {record_num}: HTTP {response.status_code} — {response.text[:200]}", "error")
            return False
            
    except httpx.ConnectError:
        log_entry(f"❌ Rekord {record_num}: Brak połączenia z {target_url}", "error")
        return False
    except httpx.TimeoutException:
        log_entry(f"❌ Rekord {record_num}: Timeout połączenia z {target_url}", "error")
        return False
    except Exception as e:
        log_entry(f"❌ Rekord {record_num}: Nieoczekiwany błąd — {str(e)}", "error")
        return False

async def submit_data(
    csv_path: str,
    mapping: Dict[str, str],
    target_url: str = "http://127.0.0.1:8010",
    concurrency: int = 5
):
    """
    Główna funkcja importu — czyta CSV i wysyła dane do API REST.
    
    Args:
        csv_path: Ścieżka do pliku CSV
        mapping: Słownik {pole_api: kolumna_csv}
        target_url: URL aplikacji 8010
        concurrency: Ile rekordów jednocześnie (domyślnie 5 = 3x szybciej niż 1)
    """
    reset_progress()
    PROGRESS_STATE["running"] = True
    PROGRESS_STATE["started_at"] = datetime.now().isoformat()
    
    log_entry(f"🚀 START importu z: {csv_path}", "info")
    log_entry(f"🎯 Cel API: {target_url}/api/participants", "info")
    log_entry(f"⚡ Współbieżność: {concurrency} rekordów równolegle", "info")
    
    # Sprawdź połączenie z API
    try:
        async with httpx.AsyncClient() as test_client:
            resp = await test_client.get(f"{target_url}/", timeout=5.0)
            log_entry(f"✅ Połączenie z {target_url} — OK (HTTP {resp.status_code})", "info")
    except Exception as e:
        log_entry(f"❌ KRYTYCZNY: Brak połączenia z {target_url}: {str(e)}", "error")
        PROGRESS_STATE["running"] = False
        PROGRESS_STATE["finished_at"] = datetime.now().isoformat()
        return

    # Wczytaj CSV
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except Exception as e:
        log_entry(f"❌ Błąd odczytu CSV: {str(e)}", "error")
        PROGRESS_STATE["running"] = False
        PROGRESS_STATE["finished_at"] = datetime.now().isoformat()
        return

    total = len(rows)
    PROGRESS_STATE["total"] = total
    log_entry(f"📋 Znaleziono {total} rekordów w pliku CSV", "info")

    # Buduj kolejkę payloadów
    payloads = []
    for i, row in enumerate(rows):
        payload, error = build_payload(row, mapping)
        if payload is None:
            log_entry(f"⚠️ Rekord {i+1} pominięty: {error}", "warning")
            payloads.append(None)
        else:
            payloads.append(payload)

    # Wysyłaj z limitem współbieżności
    semaphore = asyncio.Semaphore(concurrency)

    async def bounded_submit(client, payload, idx):
        async with semaphore:
            if payload is None:
                PROGRESS_STATE["done"] += 1
                PROGRESS_STATE["errors"] += 1
                return
            result = await submit_single(client, payload, target_url, idx + 1)
            PROGRESS_STATE["done"] += 1
            if result:
                PROGRESS_STATE["success"] += 1
            else:
                PROGRESS_STATE["errors"] += 1

    async with httpx.AsyncClient() as client:
        tasks = [bounded_submit(client, p, i) for i, p in enumerate(payloads)]
        await asyncio.gather(*tasks)

    PROGRESS_STATE["running"] = False
    PROGRESS_STATE["finished_at"] = datetime.now().isoformat()
    
    log_entry(
        f"🏁 ZAKOŃCZONO: {PROGRESS_STATE['success']}/{total} sukces, "
        f"{PROGRESS_STATE['errors']} błędów",
        "info"
    )
