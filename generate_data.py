import csv
import random
from faker import Faker
from datetime import datetime

fake = Faker('pl_PL')

def generate_pesel(birth_date, gender='M'):
    # Simple PESEL generator (not perfect validation, but structural correctness)
    # YYMMDDPPPKC
    year = birth_date.year
    month = birth_date.month
    day = birth_date.day
    
    if year >= 2000:
        month += 20
    
    yy = f"{year % 100:02d}"
    mm = f"{month:02d}"
    dd = f"{day:02d}"
    
    # PPP - serial number
    ppp = f"{random.randint(0, 999):03d}"
    
    # K - gender digit (even for F, odd for M)
    if gender == 'M':
        k = random.choice([1, 3, 5, 7, 9])
    else:
        k = random.choice([0, 2, 4, 6, 8])
        
    base = f"{yy}{mm}{dd}{ppp}{k}"
    
    # Checksum
    weights = [1, 3, 7, 9, 1, 3, 7, 9, 1, 3]
    checksum = 0
    for i in range(10):
        checksum += int(base[i]) * weights[i]
    
    last_digit = (10 - (checksum % 10)) % 10
    
    return f"{base}{last_digit}"

def generate_data(num_records=40):
    headers = [
        "first_name", "middle_name", "last_name", "maiden_name",
        "birth_date", "birth_place", "citizenship", "pesel",
        "id_document_number", "address_street", "postal_code",
        "city", "voivodeship", "phone_number", "email",
        "education", "profession", "occupational_status",
        "experience", "motivation"
    ]
    
    rows = []
    used_pesels = set()
    
    for _ in range(num_records):
        gender = random.choice(['M', 'F'])
        
        if gender == 'M':
            first_name = fake.first_name_male()
            last_name = fake.last_name_male()
            maiden_name = ""
        else:
            first_name = fake.first_name_female()
            last_name = fake.last_name_female()
            maiden_name = fake.last_name() if random.random() > 0.8 else ""

        middle_name = fake.first_name() if random.random() > 0.7 else ""
        birth_date = fake.date_of_birth(minimum_age=18, maximum_age=60)
        
        # Ensure unique PESEL
        while True:
            pesel = generate_pesel(birth_date, gender)
            if pesel not in used_pesels:
                used_pesels.add(pesel)
                break
        
        row = {
            "first_name": first_name,
            "middle_name": middle_name,
            "last_name": last_name,
            "maiden_name": maiden_name,
            "birth_date": birth_date.strftime("%Y-%m-%d"),
            "birth_place": fake.city(),
            "citizenship": "Polskie",
            "pesel": pesel,
            "id_document_number": f"{random.choice(['ABC', 'XYZ', 'DEF'])}{random.randint(100000, 999999)}",
            "address_street": f"{fake.street_name()} {fake.building_number()}",
            "postal_code": fake.postcode(),
            "city": fake.city(),
            "voivodeship": random.choice([
                "Dolnośląskie", "Kujawsko-Pomorskie", "Lubelskie", "Lubuskie",
                "Łódzkie", "Małopolskie", "Mazowieckie", "Opolskie",
                "Podkarpackie", "Podlaskie", "Pomorskie", "Śląskie",
                "Świętokrzyskie", "Warmińsko-Mazurskie", "Wielkopolskie", "Zachodniopomorskie"
            ]),
            "phone_number": fake.phone_number().replace(" ", ""),
            "email": fake.email(),
            "education": random.choice(["podstawowe", "zawodowe", "średnie", "wyższe licencjat", "wyższe magisterskie"]),
            "profession": fake.job(),
            "occupational_status": random.choice(["pracujący", "bezrobotny", "student", "przedsiębiorca"]),
            "experience": fake.sentence(),
            "motivation": fake.sentence()
        }
        rows.append(row)
        
    with open('automation/data.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"Generated {num_records} records in automation/data.csv")

if __name__ == "__main__":
    generate_data()
