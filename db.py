"""
SQLite database setup and connection management for the Hospital MCP Server.

Creates hospital.db on first run and seeds it with synthetic data.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "hospital.db"

_CREATE_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
    department_id  TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    floor          INTEGER NOT NULL,
    head_doctor_id TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS doctors (
    doctor_id        TEXT PRIMARY KEY,
    name             TEXT NOT NULL,
    specialization   TEXT NOT NULL,
    department_id    TEXT NOT NULL,
    contact          TEXT NOT NULL,
    experience_years INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS doctor_schedules (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id  TEXT NOT NULL,
    day        TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time   TEXT NOT NULL,
    available  INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
);

CREATE TABLE IF NOT EXISTS patients (
    patient_id         TEXT PRIMARY KEY,
    name               TEXT NOT NULL,
    age                INTEGER NOT NULL,
    gender             TEXT NOT NULL,
    blood_type         TEXT NOT NULL,
    contact            TEXT NOT NULL,
    assigned_doctor_id TEXT,
    admitted           INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (assigned_doctor_id) REFERENCES doctors(doctor_id)
);

CREATE TABLE IF NOT EXISTS patient_diagnoses (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT NOT NULL,
    diagnosis  TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE IF NOT EXISTS appointments (
    appointment_id TEXT PRIMARY KEY,
    patient_id     TEXT NOT NULL,
    doctor_id      TEXT NOT NULL,
    datetime       TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'scheduled',
    notes          TEXT DEFAULT '',
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (doctor_id)  REFERENCES doctors(doctor_id)
);

CREATE TABLE IF NOT EXISTS medical_records (
    record_id    TEXT PRIMARY KEY,
    patient_id   TEXT NOT NULL,
    doctor_id    TEXT NOT NULL,
    date         TEXT NOT NULL,
    diagnosis    TEXT NOT NULL,
    prescription TEXT NOT NULL,
    notes        TEXT DEFAULT '',
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (doctor_id)  REFERENCES doctors(doctor_id)
);
"""

# ── Connection helper ─────────────────────────────────────────────────────────

@contextmanager
def get_conn():
    """Context manager: yields an open sqlite3 connection, commits on success, rolls back on error."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# ── Schema creation & seeding ─────────────────────────────────────────────────

def init_db() -> None:
    """Create tables (if absent) and seed synthetic data on first run."""
    with get_conn() as conn:
        conn.executescript(_CREATE_SQL)
        if conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0] > 0:
            return  # already seeded
        _seed(conn)
        print(f"[hospital_mcp] Database initialised at {DB_PATH}", file=__import__("sys").stderr)


def _seed(conn: sqlite3.Connection) -> None:
    # ── Departments ───────────────────────────────────────────────────────────
    conn.executemany(
        "INSERT INTO departments VALUES (?,?,?,?)",
        [
            ("DEPT001", "Cardiology",  3, "DOC001"),
            ("DEPT002", "Neurology",   4, "DOC002"),
            ("DEPT003", "Orthopedics", 2, "DOC004"),
        ],
    )

    # ── Doctors ───────────────────────────────────────────────────────────────
    conn.executemany(
        "INSERT INTO doctors VALUES (?,?,?,?,?,?)",
        [
            ("DOC001", "Dr. Arjun Sharma", "Cardiologist",       "DEPT001", "+91-98001-11001", 15),
            ("DOC002", "Dr. Priya Mehta",  "Neurologist",        "DEPT002", "+91-98001-11002", 12),
            ("DOC003", "Dr. Ravi Kumar",   "Cardiologist",       "DEPT001", "+91-98001-11003",  8),
            ("DOC004", "Dr. Sneha Patil",  "Orthopedic Surgeon", "DEPT003", "+91-98001-11004", 10),
            ("DOC005", "Dr. Anil Verma",   "Neurologist",        "DEPT002", "+91-98001-11005", 20),
        ],
    )

    # ── Doctor schedules ──────────────────────────────────────────────────────
    conn.executemany(
        "INSERT INTO doctor_schedules (doctor_id, day, start_time, end_time, available) VALUES (?,?,?,?,?)",
        [
            ("DOC001", "Monday",    "09:00", "13:00", 1),
            ("DOC001", "Wednesday", "09:00", "13:00", 1),
            ("DOC001", "Friday",    "14:00", "18:00", 1),
            ("DOC002", "Tuesday",   "10:00", "14:00", 1),
            ("DOC002", "Thursday",  "10:00", "14:00", 1),
            ("DOC002", "Saturday",  "09:00", "12:00", 1),
            ("DOC003", "Monday",    "08:00", "12:00", 1),
            ("DOC003", "Tuesday",   "08:00", "12:00", 1),
            ("DOC003", "Wednesday", "08:00", "12:00", 1),
            ("DOC003", "Thursday",  "08:00", "12:00", 1),
            ("DOC003", "Friday",    "08:00", "12:00", 1),
            ("DOC004", "Monday",    "14:00", "18:00", 1),
            ("DOC004", "Wednesday", "14:00", "18:00", 1),
            ("DOC004", "Friday",    "09:00", "13:00", 1),
            ("DOC005", "Tuesday",   "15:00", "19:00", 1),
            ("DOC005", "Thursday",  "15:00", "19:00", 1),
            ("DOC005", "Saturday",  "10:00", "14:00", 1),
        ],
    )

    # ── Patients ──────────────────────────────────────────────────────────────
    conn.executemany(
        "INSERT INTO patients VALUES (?,?,?,?,?,?,?,?)",
        [
            ("PAT001", "Rohan Das",    45, "Male",   "A+",  "+91-99001-00001", "DOC001", 1),
            ("PAT002", "Sunita Rao",   62, "Female", "B+",  "+91-99001-00002", "DOC002", 1),
            ("PAT003", "Kiran Joshi",  34, "Male",   "O-",  "+91-99001-00003", "DOC004", 0),
            ("PAT004", "Meena Iyer",   55, "Female", "AB+", "+91-99001-00004", "DOC001", 1),
            ("PAT005", "Vikram Singh", 28, "Male",   "A-",  "+91-99001-00005", "DOC003", 0),
            ("PAT006", "Ananya Ghosh", 41, "Female", "O+",  "+91-99001-00006", "DOC005", 0),
            ("PAT007", "Ramesh Nair",  70, "Male",   "B-",  "+91-99001-00007", "DOC002", 1),
            ("PAT008", "Pooja Desai",  30, "Female", "A+",  "+91-99001-00008", "DOC004", 0),
            ("PAT009", "Suresh Reddy", 52, "Male",   "AB-", "+91-99001-00009", "DOC001", 0),
            ("PAT010", "Lalita Bose",  38, "Female", "O+",  "+91-99001-00010", "DOC003", 0),
        ],
    )

    # ── Patient diagnosis history ─────────────────────────────────────────────
    conn.executemany(
        "INSERT INTO patient_diagnoses (patient_id, diagnosis) VALUES (?,?)",
        [
            ("PAT001", "Hypertension"),
            ("PAT001", "Mild Arrhythmia"),
            ("PAT002", "Migraine"),
            ("PAT002", "Epilepsy"),
            ("PAT003", "Knee Ligament Tear"),
            ("PAT004", "Coronary Artery Disease"),
            ("PAT005", "Chest Pain (non-cardiac)"),
            ("PAT006", "Parkinson's Disease (early stage)"),
            ("PAT007", "Stroke (recovery)"),
            ("PAT007", "Hypertension"),
            ("PAT008", "Fracture — Right Femur"),
            ("PAT009", "Atrial Fibrillation"),
            ("PAT010", "Palpitations"),
            ("PAT010", "Anxiety-related cardiac symptoms"),
        ],
    )

    # ── Appointments ──────────────────────────────────────────────────────────
    conn.executemany(
        "INSERT INTO appointments VALUES (?,?,?,?,?,?)",
        [
            ("APT001", "PAT001", "DOC001", "2026-04-14 10:00", "scheduled", "Follow-up on arrhythmia medication"),
            ("APT002", "PAT002", "DOC002", "2026-04-15 11:00", "scheduled", "EEG review"),
            ("APT003", "PAT003", "DOC004", "2026-04-14 15:00", "scheduled", "Post-surgery physiotherapy plan"),
            ("APT004", "PAT004", "DOC001", "2026-04-16 09:30", "scheduled", "Echocardiogram results discussion"),
            ("APT005", "PAT007", "DOC002", "2026-04-10 10:00", "completed", "Monthly neurological check — stable"),
            ("APT006", "PAT005", "DOC003", "2026-04-09 09:00", "cancelled", "Patient rescheduled"),
        ],
    )

    # ── Medical records ───────────────────────────────────────────────────────
    conn.executemany(
        "INSERT INTO medical_records VALUES (?,?,?,?,?,?,?)",
        [
            ("REC001", "PAT001", "DOC001", "2026-03-10",
             "Mild Arrhythmia confirmed via Holter monitor",
             "Metoprolol 25mg once daily",
             "Patient advised to reduce caffeine and stress"),
            ("REC002", "PAT002", "DOC002", "2026-03-20",
             "Epilepsy — partial seizures, well-controlled",
             "Levetiracetam 500mg twice daily",
             "Driving restriction advised for 6 months"),
            ("REC003", "PAT007", "DOC002", "2026-04-10",
             "Stroke recovery — mild left-sided weakness improving",
             "Aspirin 75mg daily, Physiotherapy 3x/week",
             "Follow up in 4 weeks"),
        ],
    )


# Initialise on import
init_db()
