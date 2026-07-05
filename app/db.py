import json
import os

MED_FILE = "medications.json"
APP_FILE = "appointments.json"

def init_db():
    if not os.path.exists(MED_FILE):
        with open(MED_FILE, "w") as f:
            json.dump([
                {"name": "Aspirin", "dosage": "81mg", "frequency": "Daily", "time": "08:00 AM"},
                {"name": "Lisinopril", "dosage": "10mg", "frequency": "Daily", "time": "08:00 PM"},
                {"name": "Metformin", "dosage": "500mg", "frequency": "Twice daily", "time": "08:00 AM, 08:00 PM"}
            ], f, indent=2)
    if not os.path.exists(APP_FILE):
        with open(APP_FILE, "w") as f:
            json.dump([
                {"doctor": "Dr. Smith (Cardiologist)", "date": "2026-07-10", "time": "10:00 AM", "purpose": "Routine checkup"},
                {"doctor": "Dr. Davis (General Practitioner)", "date": "2026-07-15", "time": "02:30 PM", "purpose": "Follow-up visit"}
            ], f, indent=2)

def get_medications():
    init_db()
    with open(MED_FILE, "r") as f:
        return json.load(f)

def add_medication(name, dosage, frequency, time):
    init_db()
    meds = get_medications()
    meds.append({"name": name, "dosage": dosage, "frequency": frequency, "time": time})
    with open(MED_FILE, "w") as f:
        json.dump(meds, f, indent=2)
    return meds

def get_appointments():
    init_db()
    with open(APP_FILE, "r") as f:
        return json.load(f)

def add_appointment(doctor, date, time, purpose):
    init_db()
    apps = get_appointments()
    apps.append({"doctor": doctor, "date": date, "time": time, "purpose": purpose})
    with open(APP_FILE, "w") as f:
        json.dump(apps, f, indent=2)
    return apps
