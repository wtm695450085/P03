import duckdb
import os

DB_PATH = os.path.join("data", "participants.duckdb")

def verify_schema():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: Database file not found at {DB_PATH}")
        return

    conn = duckdb.connect(DB_PATH)
    try:
        result = conn.execute("DESCRIBE participants").fetchall()
        print("Table 'participants' columns:")
        for row in result:
            print(f"- {row[0]}: {row[1]}")
            
        # Check count of columns (id, created_at + 20 form fields = 22)
        expected_count = 22
        if len(result) == expected_count:
            print(f"\nSUCCESS: Column count is correct ({expected_count})")
        else:
            print(f"\nWARNING: Expected {expected_count} columns, found {len(result)}")
            
    except Exception as e:
        print(f"ERROR: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    verify_schema()
