import os
import json
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel 

# SQLAlchemy Imports
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# 1. Environment & App Setup
load_dotenv()
ADMIN_USER = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. SQLite Database Configuration
DATABASE_URL = "sqlite:///./medical.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 3. Database Table Definition
class ConsultationTable(Base):
    __tablename__ = "consultations"
    id = Column(Integer, primary_key=True, index=True)
    patient_name = Column(String)
    diagnosis_code = Column(String)
    note = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

# Create the .db file and table
Base.metadata.create_all(bind=engine)

# 4. Pydantic Models (For Data Validation)
class LoginRequest(BaseModel):
    username: str
    password: str

class Consultation(BaseModel):
    patient_name: str
    diagnosis_code: str
    note: Optional[str] = ""

# 5. Database Dependency (The "Session Opener")
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 6. Diagnosis Search Logic (From JSON)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE_DIR, "diagnoses.json")

def load_diagnoses():
    if not os.path.exists(JSON_PATH):
        return []
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

DIAGNOSIS_DATA = load_diagnoses()

# --- ENDPOINTS ---

@app.post("/login")
def login(data: LoginRequest):
    if data.username == ADMIN_USER and data.password == ADMIN_PASSWORD:
        return {"access_token": "fake-jwt", "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/diagnosis")
def search_diagnosis(search: str):
    search_term = search.lower()
    return [d for d in DIAGNOSIS_DATA if search_term in d["code"].lower() or search_term in d["description"].lower()]

@app.post("/consultation")
def save_consultation(c: Consultation, db: Session = Depends(get_db)):
    # Create a database record
    new_record = ConsultationTable(
        patient_name=c.patient_name,
        diagnosis_code=c.diagnosis_code,
        note=c.note
    )
    db.add(new_record)
    db.commit() # Save to medical.db
    db.refresh(new_record)
    return {"status": "success", "id": new_record.id}

@app.get("/consultation")
def get_consultations(db: Session = Depends(get_db)):
    # Fetch all records from SQLite
    return db.query(ConsultationTable).all()

# DELETE a consultation
@app.delete("/consultation/{c_id}")
def delete_consultation(c_id: int, db: Session = Depends(get_db)):
    db_item = db.query(ConsultationTable).filter(ConsultationTable.id == c_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Not found")
    db.delete(db_item)
    db.commit()
    return {"status": "deleted"}

# EDIT (Update) a consultation
@app.put("/consultation/{c_id}")
def update_consultation(c_id: int, c: Consultation, db: Session = Depends(get_db)):
    db_item = db.query(ConsultationTable).filter(ConsultationTable.id == c_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Not found")
    
    db_item.patient_name = c.patient_name
    db_item.diagnosis_code = c.diagnosis_code
    db_item.note = c.note
    
    db.commit()
    return {"status": "updated"}    