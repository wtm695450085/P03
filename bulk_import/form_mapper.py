import re
from typing import List, Dict

# Target fields from the HTML form
TARGET_FIELDS = {
    "first_name": ["imie", "imię", "name", "first", "firstname"],
    "middle_name": ["drugie", "middle", "second"],
    "last_name": ["nazwisko", "surname", "last", "lastname"],
    "maiden_name": ["panieńskie", "panienskie", "maiden"],
    "birth_date": ["data urodzenia", "urodzony", "birth", "dob", "data_urodzenia"],
    "birth_place": ["miejsce urodzenia", "miejsce", "place", "birth_place"],
    "citizenship": ["obywatelstwo", "kraj", "citizenship"],
    "pesel": ["pesel", "nr pesel", "numer pesel"],
    "id_document_number": ["dowód", "paszport", "nr dowodu", "document", "id_number"],
    "address_street": ["ulica", "adres", "street", "address", "zamieszkania"],
    "postal_code": ["kod", "pocztowy", "zip", "postal"],
    "city": ["miasto", "miejscowosc", "miejscowość", "city", "town"],
    "voivodeship": ["województwo", "wojewodztwo", "region", "province"],
    "phone_number": ["telefon", "tel", "komórka", "phone", "mobile"],
    "email": ["email", "e-mail", "mail", "adres e-mail"],
    "education": ["wykształcenie", "edukacja", "education", "szkoła"],
    "profession": ["zawód", "stanowisko", "profession", "job", "occupation"],
    "occupational_status": ["status", "zatrudnienie", "status zawodowy"],
    "experience": ["doświadczenie", "praktyka", "experience"],
    "motivation": ["motywacja", "cel", "motivation"]
}

def normalize_text(text: str) -> str:
    """Normalizes text for comparison: lower case, remove special chars."""
    text = text.lower()
    text = re.sub(r'[^a-z0-9ąęćłńóśźż\s]', '', text)
    return text.strip()

def map_columns(csv_headers: List[str]) -> Dict[str, str]:
    """
    Maps CSV headers to target form fields using heuristics.
    Returns a dictionary: { target_field: csv_header_index_or_name }
    If no match found, value is None.
    """
    mapping = {}
    used_headers = set()

    # Create a simplified version of headers for matching
    normalized_headers = {h: normalize_text(h) for h in csv_headers}

    for target, keywords in TARGET_FIELDS.items():
        best_match = None
        best_ratio = 0.0

        for header_orig, header_norm in normalized_headers.items():
            if header_orig in used_headers:
                continue
            
            # 1. Exact match with keywords
            for keyword in keywords:
                if keyword == header_norm:
                    best_match = header_orig
                    best_ratio = 1.0
                    break
                # Partial match (keyword in header)
                if keyword in header_norm:
                    best_match = header_orig
                    best_ratio = 0.8 # Lower priority than exact
            
            if best_ratio == 1.0:
                break
        
        if best_match:
            mapping[target] = best_match
            # We don't mark as used yet because one CSV column might map to multiple fields theoretically, 
            # though practically usually 1:1. Let's allow reuse for now or refine if needed.
            # In this case 1:1 is safer to avoid dupes.
            used_headers.add(best_match)
        else:
            mapping[target] = None
            
    return mapping
