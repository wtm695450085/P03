from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
from app.database import get_db_connection
from app.models import ParticipantCreate, ParticipantResponse
import duckdb
from typing import List

app = FastAPI(title="Formularz Uczestnika Kursu")

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Templates
templates = Jinja2Templates(directory="app/templates")

@app.get("/")
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/participants", response_model=ParticipantResponse)
async def create_participant(participant: ParticipantCreate):
    conn = get_db_connection()
    try:
        # Check for duplicates
        existing = conn.execute(
            "SELECT id FROM participants WHERE pesel = ? OR id_document_number = ?",
            [participant.pesel, participant.id_document_number]
        ).fetchone()
        
        if existing:
            raise HTTPException(status_code=400, detail="Uczestnik o podanym numerze PESEL lub numerze dokumentu już istnieje.")

        # Insert new participant
        # DuckDB generic insert. 
        # Using a parameterized query to prevent SQL injection.
        # We need to list columns explicitly or trust the order. Explicit is safer.
        query = """
            INSERT INTO participants (
                first_name, middle_name, last_name, maiden_name, birth_date, birth_place,
                citizenship, pesel, id_document_number, address_street, postal_code, city,
                voivodeship, phone_number, email, education, profession, occupational_status,
                experience, motivation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            RETURNING id, created_at
        """
        
        values = [
            participant.first_name, participant.middle_name, participant.last_name, participant.maiden_name,
            participant.birth_date, participant.birth_place, participant.citizenship, participant.pesel,
            participant.id_document_number, participant.address_street, participant.postal_code, participant.city,
            participant.voivodeship, participant.phone_number, participant.email, participant.education,
            participant.profession, participant.occupational_status, participant.experience, participant.motivation
        ]
        
        result = conn.execute(query, values).fetchone()
        new_id = result[0]
        created_at = result[1]
        
        # Construct response
        response_data = participant.model_dump()
        response_data['id'] = new_id
        response_data['created_at'] = str(created_at)
        
        return response_data
        
    except duckdb.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")
    finally:
        conn.close()

@app.get("/api/participants/search", response_model=List[ParticipantResponse])
async def search_participants(query: str):
    if len(query) < 2:
        return []

    conn = get_db_connection()
    try:
        # Search by last_name with prefix match (LIKE 'query%')
        sql = "SELECT * FROM participants WHERE last_name ILIKE ?"
        # ILIKE is case-insensitive in Postgres/DuckDB usually
        
        rows = conn.execute(sql, [f"{query}%"]).fetchall()
        
        results = []
        columns = [
            'id', 'first_name', 'middle_name', 'last_name', 'maiden_name', 'birth_date', 'birth_place',
            'citizenship', 'pesel', 'id_document_number', 'address_street', 'postal_code', 'city',
            'voivodeship', 'phone_number', 'email', 'education', 'profession', 'occupational_status',
            'experience', 'motivation', 'created_at'
        ]
        
        for row in rows:
            data = dict(zip(columns, row))
            # Convert generic types to match Pydantic expectations if needed
            # Dates might come as native date objects, which Pydantic handles.
            # created_at might be datetime.
            if data['created_at']:
                data['created_at'] = str(data['created_at'])
            
            results.append(data)
            
        return results

    except Exception as e:
        print(f"Search error: {e}")
        raise HTTPException(status_code=500, detail="Search failed")
    finally:
        conn.close()

