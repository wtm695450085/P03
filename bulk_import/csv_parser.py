import csv
from typing import List, Tuple

def parse_csv_preview(file_path: str, preview_rows: int = 5) -> Tuple[List[str], List[List[str]]]:
    """
    Parses a CSV file and returns headers and a preview of the data.
    Attempts to detect delimiter automatically.
    """
    try:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            # Simple sniffer to detect delimiter
            sample = f.read(1024)
            f.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample)
            except csv.Error:
                dialect = csv.excel # Fallback
            
            reader = csv.reader(f, dialect)
            headers = next(reader, [])
            
            data = []
            for i, row in enumerate(reader):
                if i >= preview_rows:
                    break
                data.append(row)
                
            return headers, data
    except Exception as e:
        print(f"Error parsing CSV: {e}")
        return [], []
