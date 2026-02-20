from fastapi import FastAPI, Request, UploadFile, File, Form, BackgroundTasks
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
import shutil
import os
import json
from .csv_parser import parse_csv_preview
from .form_mapper import map_columns, TARGET_FIELDS
from .submit_engine import submit_data, PROGRESS_STATE

app = FastAPI(title="Bulk Import — Port 8020")

# Mount static files
app.mount("/static", StaticFiles(directory="bulk_import/static"), name="static")

# Templates
templates = Jinja2Templates(directory="bulk_import/templates")

UPLOAD_DIR = "bulk_import/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# URL docelowego serwera (8010) — używamy localhost bo obie apki są na tym samym VPS
TARGET_APP_URL = os.environ.get("TARGET_APP_URL", "http://127.0.0.1:8010")

# Store current mapping session (simple memory store for MVP)
SESSION_DATA = {}


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload", response_class=HTMLResponse)
async def upload_file(request: Request, file: UploadFile = File(...)):
    file_location = f"{UPLOAD_DIR}/{file.filename}"
    with open(file_location, "wb+") as file_object:
        shutil.copyfileobj(file.file, file_object)
    
    # Parse CSV for preview
    headers, preview_data = parse_csv_preview(file_location)
    
    # Generate heuristic mapping
    mapping = map_columns(headers)
    
    # Save session data
    session_id = "default"
    SESSION_DATA[session_id] = {
        "filename": file.filename,
        "filepath": file_location,
        "headers": headers
    }

    return templates.TemplateResponse("preview.html", {
        "request": request,
        "headers": headers,
        "data": preview_data,
        "filename": file.filename,
        "mapping": mapping,
        "target_fields": TARGET_FIELDS.keys()
    })


@app.post("/confirm_mapping")
async def confirm_mapping(request: Request, background_tasks: BackgroundTasks):
    form_data = await request.form()
    # Filter out empty mappings
    mapping = {k: v for k, v in form_data.items() if k in TARGET_FIELDS and v}
    
    session = SESSION_DATA.get("default")
    if not session:
        return RedirectResponse("/")

    # Sprawdź czy import już trwa
    if PROGRESS_STATE.get("running"):
        return JSONResponse(
            content={"error": "Import jest już w toku. Poczekaj na zakończenie."},
            status_code=409
        )

    # Trigger background task z poprawnym URL i współbieżnością 5
    background_tasks.add_task(
        submit_data,
        session["filepath"],
        mapping,
        TARGET_APP_URL,
        5  # concurrency = 5 równoległych requestów
    )
    
    return templates.TemplateResponse("submit_progress.html", {
        "request": request,
        "mapping_json": json.dumps(mapping),
        "filename": session["filename"],
        "target_url": TARGET_APP_URL
    })


@app.get("/progress")
async def get_progress():
    """Zwraca aktualny stan importu — używany przez polling na froncie."""
    state = PROGRESS_STATE.copy()
    # Oblicz procent
    if state["total"] > 0:
        state["percent"] = round((state["done"] / state["total"]) * 100, 1)
    else:
        state["percent"] = 0
    return JSONResponse(content=state)


@app.get("/logs")
async def get_logs():
    """Zwraca logi importu (kompatybilność wsteczna)."""
    logs_html = []
    for entry in PROGRESS_STATE.get("logs", []):
        level = entry.get("level", "info")
        msg = entry.get("message", "")
        time = entry.get("time", "")
        logs_html.append(f"<div class='log-entry {level}'>[{time}] {msg}</div>")
    return JSONResponse(content={"logs": logs_html})
