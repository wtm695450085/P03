import uvicorn
from app.database import init_db
import os

if __name__ == "__main__":
    # Initialize database on startup
    if not os.path.exists(os.path.join("data", "participants.duckdb")):
        print("Initializing database...")
        os.makedirs("data", exist_ok=True)
        init_db()
    
    print("Starting server at http://127.0.0.1:8000")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
