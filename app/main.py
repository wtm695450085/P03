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
        sql = "SELECT * FROM participants WHERE last_name ILIKE ?"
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
            if data['created_at']:
                data['created_at'] = str(data['created_at'])
            results.append(data)
            
        return results

    except Exception as e:
        print(f"Search error: {e}")
        raise HTTPException(status_code=500, detail="Search failed")
    finally:
        conn.close()


@app.get("/api/count")
async def get_participant_count():
    """Zwraca liczbę uczestników w bazie — używany przez licznik live na stronie."""
    conn = get_db_connection()
    try:
        result = conn.execute("SELECT COUNT(*) FROM participants").fetchone()
        count = result[0] if result else 0
        return JSONResponse(content={"count": count})
    except Exception as e:
        return JSONResponse(content={"count": 0, "error": str(e)})
    finally:
        conn.close()


@app.get("/api/recent")
async def get_recent_participants(limit: int = 5):
    """Zwraca ostatnio dodanych uczestników — używany przez live feed na stronie."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT id, first_name, last_name, created_at FROM participants ORDER BY id DESC LIMIT ?",
            [limit]
        ).fetchall()
        result = [
            {
                "id": r[0],
                "first_name": r[1],
                "last_name": r[2],
                "created_at": str(r[3])
            }
            for r in rows
        ]
        return JSONResponse(content={"recent": result})
    except Exception as e:
        return JSONResponse(content={"recent": [], "error": str(e)})
    finally:
        conn.close()
