"""
In-memory mock data for the Hospital MCP Server demo.
All data is stored as plain Python dicts for simplicity.
"""

# ── Departments ───────────────────────────────────────────────────────────────

DEPARTMENTS: dict[str, dict] = {
    "DEPT001": {
        "department_id": "DEPT001",
        "name": "Cardiology",
        "floor": 3,
        "head_doctor_id": "DOC001",
    },
    "DEPT002": {
        "department_id": "DEPT002",
        "name": "Neurology",
        "floor": 4,
        "head_doctor_id": "DOC002",
    },
    "DEPT003": {
        "department_id": "DEPT003",
        "name": "Orthopedics",
        "floor": 2,
        "head_doctor_id": "DOC004",
    },
}

# ── Doctors ───────────────────────────────────────────────────────────────────

DOCTORS: dict[str, dict] = {
    "DOC001": {
        "doctor_id": "DOC001",
        "name": "Dr. Arjun Sharma",
        "specialization": "Cardiologist",
        "department_id": "DEPT001",
        "contact": "+91-98001-11001",
        "experience_years": 15,
    },
    "DOC002": {
        "doctor_id": "DOC002",
        "name": "Dr. Priya Mehta",
        "specialization": "Neurologist",
        "department_id": "DEPT002",
        "contact": "+91-98001-11002",
        "experience_years": 12,
    },
    "DOC003": {
        "doctor_id": "DOC003",
        "name": "Dr. Ravi Kumar",
        "specialization": "Cardiologist",
        "department_id": "DEPT001",
        "contact": "+91-98001-11003",
        "experience_years": 8,
    },
    "DOC004": {
        "doctor_id": "DOC004",
        "name": "Dr. Sneha Patil",
        "specialization": "Orthopedic Surgeon",
        "department_id": "DEPT003",
        "contact": "+91-98001-11004",
        "experience_years": 10,
    },
    "DOC005": {
        "doctor_id": "DOC005",
        "name": "Dr. Anil Verma",
        "specialization": "Neurologist",
        "department_id": "DEPT002",
        "contact": "+91-98001-11005",
        "experience_years": 20,
    },
}

# ── Doctor Schedules ──────────────────────────────────────────────────────────
# Each entry: which doctor works on which day, and their slot window.

SCHEDULES: list[dict] = [
    # Dr. Arjun Sharma — Mon, Wed, Fri
    {"doctor_id": "DOC001", "day": "Monday",    "start_time": "09:00", "end_time": "13:00", "available": True},
    {"doctor_id": "DOC001", "day": "Wednesday", "start_time": "09:00", "end_time": "13:00", "available": True},
    {"doctor_id": "DOC001", "day": "Friday",    "start_time": "14:00", "end_time": "18:00", "available": True},

    # Dr. Priya Mehta — Tue, Thu
    {"doctor_id": "DOC002", "day": "Tuesday",   "start_time": "10:00", "end_time": "14:00", "available": True},
    {"doctor_id": "DOC002", "day": "Thursday",  "start_time": "10:00", "end_time": "14:00", "available": True},
    {"doctor_id": "DOC002", "day": "Saturday",  "start_time": "09:00", "end_time": "12:00", "available": True},

    # Dr. Ravi Kumar — Mon–Fri mornings
    {"doctor_id": "DOC003", "day": "Monday",    "start_time": "08:00", "end_time": "12:00", "available": True},
    {"doctor_id": "DOC003", "day": "Tuesday",   "start_time": "08:00", "end_time": "12:00", "available": True},
    {"doctor_id": "DOC003", "day": "Wednesday", "start_time": "08:00", "end_time": "12:00", "available": True},
    {"doctor_id": "DOC003", "day": "Thursday",  "start_time": "08:00", "end_time": "12:00", "available": True},
    {"doctor_id": "DOC003", "day": "Friday",    "start_time": "08:00", "end_time": "12:00", "available": True},

    # Dr. Sneha Patil — Mon, Wed, Fri afternoons
    {"doctor_id": "DOC004", "day": "Monday",    "start_time": "14:00", "end_time": "18:00", "available": True},
    {"doctor_id": "DOC004", "day": "Wednesday", "start_time": "14:00", "end_time": "18:00", "available": True},
    {"doctor_id": "DOC004", "day": "Friday",    "start_time": "09:00", "end_time": "13:00", "available": True},

    # Dr. Anil Verma — Tue, Thu, Sat
    {"doctor_id": "DOC005", "day": "Tuesday",   "start_time": "15:00", "end_time": "19:00", "available": True},
    {"doctor_id": "DOC005", "day": "Thursday",  "start_time": "15:00", "end_time": "19:00", "available": True},
    {"doctor_id": "DOC005", "day": "Saturday",  "start_time": "10:00", "end_time": "14:00", "available": True},
]

# ── Patients ──────────────────────────────────────────────────────────────────

PATIENTS: dict[str, dict] = {
    "PAT001": {
        "patient_id": "PAT001",
        "name": "Rohan Das",
        "age": 45,
        "gender": "Male",
        "blood_type": "A+",
        "contact": "+91-99001-00001",
        "assigned_doctor_id": "DOC001",
        "admitted": True,
        "diagnosis_history": ["Hypertension", "Mild Arrhythmia"],
    },
    "PAT002": {
        "patient_id": "PAT002",
        "name": "Sunita Rao",
        "age": 62,
        "gender": "Female",
        "blood_type": "B+",
        "contact": "+91-99001-00002",
        "assigned_doctor_id": "DOC002",
        "admitted": True,
        "diagnosis_history": ["Migraine", "Epilepsy"],
    },
    "PAT003": {
        "patient_id": "PAT003",
        "name": "Kiran Joshi",
        "age": 34,
        "gender": "Male",
        "blood_type": "O-",
        "contact": "+91-99001-00003",
        "assigned_doctor_id": "DOC004",
        "admitted": False,
        "diagnosis_history": ["Knee Ligament Tear"],
    },
    "PAT004": {
        "patient_id": "PAT004",
        "name": "Meena Iyer",
        "age": 55,
        "gender": "Female",
        "blood_type": "AB+",
        "contact": "+91-99001-00004",
        "assigned_doctor_id": "DOC001",
        "admitted": True,
        "diagnosis_history": ["Coronary Artery Disease"],
    },
    "PAT005": {
        "patient_id": "PAT005",
        "name": "Vikram Singh",
        "age": 28,
        "gender": "Male",
        "blood_type": "A-",
        "contact": "+91-99001-00005",
        "assigned_doctor_id": "DOC003",
        "admitted": False,
        "diagnosis_history": ["Chest Pain (non-cardiac)"],
    },
    "PAT006": {
        "patient_id": "PAT006",
        "name": "Ananya Ghosh",
        "age": 41,
        "gender": "Female",
        "blood_type": "O+",
        "contact": "+91-99001-00006",
        "assigned_doctor_id": "DOC005",
        "admitted": False,
        "diagnosis_history": ["Parkinson's Disease (early stage)"],
    },
    "PAT007": {
        "patient_id": "PAT007",
        "name": "Ramesh Nair",
        "age": 70,
        "gender": "Male",
        "blood_type": "B-",
        "contact": "+91-99001-00007",
        "assigned_doctor_id": "DOC002",
        "admitted": True,
        "diagnosis_history": ["Stroke (recovery)", "Hypertension"],
    },
    "PAT008": {
        "patient_id": "PAT008",
        "name": "Pooja Desai",
        "age": 30,
        "gender": "Female",
        "blood_type": "A+",
        "contact": "+91-99001-00008",
        "assigned_doctor_id": "DOC004",
        "admitted": False,
        "diagnosis_history": ["Fracture — Right Femur"],
    },
    "PAT009": {
        "patient_id": "PAT009",
        "name": "Suresh Reddy",
        "age": 52,
        "gender": "Male",
        "blood_type": "AB-",
        "contact": "+91-99001-00009",
        "assigned_doctor_id": "DOC001",
        "admitted": False,
        "diagnosis_history": ["Atrial Fibrillation"],
    },
    "PAT010": {
        "patient_id": "PAT010",
        "name": "Lalita Bose",
        "age": 38,
        "gender": "Female",
        "blood_type": "O+",
        "contact": "+91-99001-00010",
        "assigned_doctor_id": "DOC003",
        "admitted": False,
        "diagnosis_history": ["Palpitations", "Anxiety-related cardiac symptoms"],
    },
}

# ── Appointments ──────────────────────────────────────────────────────────────

APPOINTMENTS: dict[str, dict] = {
    "APT001": {
        "appointment_id": "APT001",
        "patient_id": "PAT001",
        "doctor_id": "DOC001",
        "datetime": "2026-04-14 10:00",
        "status": "scheduled",
        "notes": "Follow-up on arrhythmia medication",
    },
    "APT002": {
        "appointment_id": "APT002",
        "patient_id": "PAT002",
        "doctor_id": "DOC002",
        "datetime": "2026-04-15 11:00",
        "status": "scheduled",
        "notes": "EEG review",
    },
    "APT003": {
        "appointment_id": "APT003",
        "patient_id": "PAT003",
        "doctor_id": "DOC004",
        "datetime": "2026-04-14 15:00",
        "status": "scheduled",
        "notes": "Post-surgery physiotherapy plan",
    },
    "APT004": {
        "appointment_id": "APT004",
        "patient_id": "PAT004",
        "doctor_id": "DOC001",
        "datetime": "2026-04-16 09:30",
        "status": "scheduled",
        "notes": "Echocardiogram results discussion",
    },
    "APT005": {
        "appointment_id": "APT005",
        "patient_id": "PAT007",
        "doctor_id": "DOC002",
        "datetime": "2026-04-10 10:00",
        "status": "completed",
        "notes": "Monthly neurological check — stable",
    },
    "APT006": {
        "appointment_id": "APT006",
        "patient_id": "PAT005",
        "doctor_id": "DOC003",
        "datetime": "2026-04-09 09:00",
        "status": "cancelled",
        "notes": "Patient rescheduled",
    },
}

# Auto-increment counter for new appointments
_next_appointment_num = 7
_next_record_num = 4

# ── Medical Records ───────────────────────────────────────────────────────────

MEDICAL_RECORDS: dict[str, dict] = {
    "REC001": {
        "record_id": "REC001",
        "patient_id": "PAT001",
        "doctor_id": "DOC001",
        "date": "2026-03-10",
        "diagnosis": "Mild Arrhythmia confirmed via Holter monitor",
        "prescription": "Metoprolol 25mg once daily",
        "notes": "Patient advised to reduce caffeine and stress",
    },
    "REC002": {
        "record_id": "REC002",
        "patient_id": "PAT002",
        "doctor_id": "DOC002",
        "date": "2026-03-20",
        "diagnosis": "Epilepsy — partial seizures, well-controlled",
        "prescription": "Levetiracetam 500mg twice daily",
        "notes": "Driving restriction advised for 6 months",
    },
    "REC003": {
        "record_id": "REC003",
        "patient_id": "PAT007",
        "doctor_id": "DOC002",
        "date": "2026-04-10",
        "diagnosis": "Stroke recovery — mild left-sided weakness improving",
        "prescription": "Aspirin 75mg daily, Physiotherapy 3x/week",
        "notes": "Follow up in 4 weeks",
    },
}
