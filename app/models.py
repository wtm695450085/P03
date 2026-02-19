from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import date
import re

class ParticipantBase(BaseModel):
    first_name: str = Field(..., min_length=1, description="Imię")
    middle_name: Optional[str] = Field(None, description="Drugie imię")
    last_name: str = Field(..., min_length=1, description="Nazwisko")
    maiden_name: Optional[str] = Field(None, description="Nazwisko panieńskie")
    birth_date: date = Field(..., description="Data urodzenia")
    birth_place: str = Field(..., min_length=1, description="Miejsce urodzenia")
    citizenship: str = Field(..., min_length=1, description="Obywatelstwo")
    pesel: str = Field(..., min_length=11, max_length=11, description="Numer PESEL")
    id_document_number: str = Field(..., min_length=1, description="Numer dowodu lub paszportu")
    address_street: str = Field(..., min_length=1, description="Adres zamieszkania (ulica, nr)")
    postal_code: str = Field(..., min_length=1, description="Kod pocztowy")
    city: str = Field(..., min_length=1, description="Miejscowość")
    voivodeship: str = Field(..., min_length=1, description="Województwo")
    phone_number: str = Field(..., min_length=1, description="Numer telefonu")
    email: EmailStr = Field(..., description="Adres e-mail")
    education: str = Field(..., min_length=1, description="Wykształcenie")
    profession: str = Field(..., min_length=1, description="Zawód")
    occupational_status: str = Field(..., min_length=1, description="Status zawodowy")
    experience: Optional[str] = Field(None, description="Doświadczenie")
    motivation: Optional[str] = Field(None, description="Motywacja")

    @validator('pesel')
    def validate_pesel_digits(cls, v):
        if not v.isdigit():
            raise ValueError('PESEL musi składać się wyłącznie z cyfr')
        return v

class ParticipantCreate(ParticipantBase):
    pass

class ParticipantResponse(ParticipantBase):
    id: int
    created_at: Optional[str] = None # Simplified for now, DuckDB returns datetime

    class Config:
        from_attributes = True
