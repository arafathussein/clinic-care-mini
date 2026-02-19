from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

# Existing User schemas...

class ConsultationCreate(BaseModel):
    patient_name: str
    diagnosis_code: str
    note: str

class ConsultationOut(ConsultationCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class Diagnosis(BaseModel):
    code: str
    description: str