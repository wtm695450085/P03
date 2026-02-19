import duckdb
import os

DB_PATH = os.path.join("data", "participants.duckdb")

def get_db_connection():
    """Returns a connection to the DuckDB database."""
    conn = duckdb.connect(DB_PATH)
    return conn

def init_db():
    """Initializes the database with the participants table."""
    conn = get_db_connection()
    
    # Create sequence for ID if it doesn't exist (DuckDB handles auto-increment differently depending on version, 
    # but SERIAL or SEQUENCE is standard. Using CREATE SEQUENCE + DEFAULT nextval rules for broad compatibility 
    # or just simple INTEGER PRIMARY KEY implied sequence in some versions. 
    # For DuckDB, 'INTEGER PRIMARY KEY' usually does NOT auto-increment by default in the same way SQLite does 
    # without a specific sequence in older versions, but 'SEQUENCE' is robust).
    
    conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS seq_participant_id START 1;
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS participants (
            id INTEGER PRIMARY KEY DEFAULT nextval('seq_participant_id'),
            first_name VARCHAR NOT NULL,
            middle_name VARCHAR,
            last_name VARCHAR NOT NULL,
            maiden_name VARCHAR,
            birth_date DATE NOT NULL,
            birth_place VARCHAR NOT NULL,
            citizenship VARCHAR NOT NULL,
            pesel VARCHAR NOT NULL UNIQUE,
            id_document_number VARCHAR NOT NULL UNIQUE,
            address_street VARCHAR NOT NULL,
            postal_code VARCHAR NOT NULL,
            city VARCHAR NOT NULL,
            voivodeship VARCHAR NOT NULL,
            phone_number VARCHAR NOT NULL,
            email VARCHAR NOT NULL,
            education VARCHAR NOT NULL,
            profession VARCHAR NOT NULL,
            occupational_status VARCHAR NOT NULL,
            experience VARCHAR,
            motivation VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    conn.close()
    print(f"Database initialized at {DB_PATH}")

if __name__ == "__main__":
    # Ensure data directory exists
    os.makedirs("data", exist_ok=True)
    init_db()
