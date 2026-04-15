#!/usr/bin/env python3
"""
Hospital MCP Server — FastMCP server backed by SQLite.

Serves over streamable HTTP with OAuth 2.0 for Claude web compatibility.

Usage:
  # HTTP mode (Claude web / ngrok):
  SERVER_URL=https://your-ngrok-url.ngrok-free.app uv run python hospital_mcp.py

  # stdio mode (Claude Code CLI):
  uv run python hospital_mcp.py --stdio
"""

import json
import os
import sqlite3
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field
from starlette.requests import Request
from starlette.responses import JSONResponse, HTMLResponse, RedirectResponse
from mcp.server.fastmcp import FastMCP

import db  # creates hospital.db and seeds it on first import

# ── Server setup ──────────────────────────────────────────────────────────────

SERVER_URL = os.environ.get("SERVER_URL", "http://localhost:8001").rstrip("/")

# No auth enforcement — /mcp is publicly accessible.
# We still serve the OAuth discovery endpoints so Claude web can get past
# its discovery phase and connect directly.
mcp = FastMCP("hospital_mcp")


# ── OAuth discovery endpoints (no enforcement) ────────────────────────────────

@mcp.custom_route("/.well-known/oauth-protected-resource", methods=["GET"])
async def oauth_protected_resource(request: Request) -> JSONResponse:
    return JSONResponse({
        "resource": SERVER_URL + "/",
        "authorization_servers": [SERVER_URL + "/"],
        "bearer_methods_supported": ["header"],
    })


@mcp.custom_route("/.well-known/oauth-authorization-server", methods=["GET"])
async def oauth_authorization_server(request: Request) -> JSONResponse:
    return JSONResponse({
        "issuer": SERVER_URL + "/",
        "authorization_endpoint": SERVER_URL + "/oauth/authorize",
        "token_endpoint": SERVER_URL + "/oauth/token",
        "registration_endpoint": SERVER_URL + "/oauth/register",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code"],
        "code_challenge_methods_supported": ["S256"],
    })


@mcp.custom_route("/oauth/approve", methods=["GET"])
async def oauth_approve(request: Request) -> HTMLResponse:
    return HTMLResponse("<h2>Demo server — no auth required.</h2>", status_code=200)


# (Kept for completeness — Claude web never calls these in practice)
@mcp.custom_route("/oauth/register", methods=["POST"])
async def oauth_register(request: Request) -> JSONResponse:
    body = await request.json()
    return JSONResponse({**body, "client_id": "demo-client", "client_secret": "demo-secret"})


@mcp.custom_route("/oauth/authorize", methods=["GET"])
async def oauth_authorize(request: Request) -> HTMLResponse:
    return HTMLResponse("<h2>Demo auth — auto approved.</h2>")


@mcp.custom_route("/oauth/token", methods=["POST"])
async def oauth_token(request: Request) -> JSONResponse:
    return JSONResponse({
        "access_token": "demo-token",
        "token_type": "bearer",
        "expires_in": 3600,
    })


# ── Shared DB helpers ─────────────────────────────────────────────────────────

def _row(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> dict | None:
    """Fetch one row as a plain dict, or None."""
    row = conn.execute(sql, params).fetchone()
    return dict(row) if row else None


def _rows(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    """Fetch all rows as plain dicts."""
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def _fetch_patient(conn: sqlite3.Connection, patient_id: str) -> dict | None:
    patient = _row(conn, "SELECT * FROM patients WHERE patient_id = ?", (patient_id,))
    if not patient:
        return None
    patient["admitted"] = bool(patient["admitted"])
    diagnoses = _rows(conn, "SELECT diagnosis FROM patient_diagnoses WHERE patient_id = ?", (patient_id,))
    patient["diagnosis_history"] = [d["diagnosis"] for d in diagnoses]
    return patient


def _fetch_doctor(conn: sqlite3.Connection, doctor_id: str) -> dict | None:
    return _row(conn, "SELECT * FROM doctors WHERE doctor_id = ?", (doctor_id,))


def _doctor_name(conn: sqlite3.Connection, doctor_id: str) -> str:
    doc = _row(conn, "SELECT name FROM doctors WHERE doctor_id = ?", (doctor_id,))
    return doc["name"] if doc else doctor_id


def _patient_name(conn: sqlite3.Connection, patient_id: str) -> str:
    pat = _row(conn, "SELECT name FROM patients WHERE patient_id = ?", (patient_id,))
    return pat["name"] if pat else patient_id


def _dept_name(conn: sqlite3.Connection, dept_id: str) -> str:
    dept = _row(conn, "SELECT name FROM departments WHERE department_id = ?", (dept_id,))
    return dept["name"] if dept else dept_id


def _next_appointment_id(conn: sqlite3.Connection) -> str:
    row = conn.execute(
        "SELECT MAX(CAST(SUBSTR(appointment_id, 4) AS INTEGER)) FROM appointments"
    ).fetchone()
    n = (row[0] or 0) + 1
    return f"APT{n:03d}"


def _next_record_id(conn: sqlite3.Connection) -> str:
    row = conn.execute(
        "SELECT MAX(CAST(SUBSTR(record_id, 4) AS INTEGER)) FROM medical_records"
    ).fetchone()
    n = (row[0] or 0) + 1
    return f"REC{n:03d}"


def _time_in_slot(check: str, start: str, end: str) -> bool:
    return start <= check < end


# ── Markdown formatters ───────────────────────────────────────────────────────

def _fmt_patient(p: dict, conn: sqlite3.Connection) -> str:
    return (
        f"## {p['name']} ({p['patient_id']})\n"
        f"- **Age / Gender**: {p['age']} / {p['gender']}\n"
        f"- **Blood Type**: {p['blood_type']}\n"
        f"- **Contact**: {p['contact']}\n"
        f"- **Admitted**: {'Yes' if p['admitted'] else 'No'}\n"
        f"- **Assigned Doctor**: {_doctor_name(conn, p['assigned_doctor_id'])} ({p['assigned_doctor_id']})\n"
        f"- **Diagnosis History**: {', '.join(p.get('diagnosis_history', [])) or 'None'}\n"
    )


def _fmt_doctor(d: dict, conn: sqlite3.Connection) -> str:
    return (
        f"## {d['name']} ({d['doctor_id']})\n"
        f"- **Specialization**: {d['specialization']}\n"
        f"- **Department**: {_dept_name(conn, d['department_id'])} ({d['department_id']})\n"
        f"- **Experience**: {d['experience_years']} years\n"
        f"- **Contact**: {d['contact']}\n"
    )


def _fmt_appointment(a: dict, conn: sqlite3.Connection) -> str:
    return (
        f"## Appointment {a['appointment_id']}\n"
        f"- **Patient**: {_patient_name(conn, a['patient_id'])} ({a['patient_id']})\n"
        f"- **Doctor**: {_doctor_name(conn, a['doctor_id'])} ({a['doctor_id']})\n"
        f"- **Date/Time**: {a['datetime']}\n"
        f"- **Status**: {a['status'].capitalize()}\n"
        f"- **Notes**: {a['notes'] or '—'}\n"
    )


def _fmt_schedule(rows: list[dict]) -> str:
    if not rows:
        return "No schedule entries found."
    lines = []
    for r in sorted(rows, key=lambda x: x["day"]):
        avail = "Available" if r["available"] else "Unavailable"
        lines.append(f"- **{r['day']}**: {r['start_time']} – {r['end_time']}  ({avail})")
    return "\n".join(lines)


# ── Pydantic input models ─────────────────────────────────────────────────────

_CFG = ConfigDict(str_strip_whitespace=True, extra="forbid")
_FMT = Field(default="markdown", description="Output format: 'markdown' or 'json'")
ResponseFormat = Literal["markdown", "json"]


class PatientIdInput(BaseModel):
    model_config = _CFG
    patient_id: str = Field(..., description="Patient ID, e.g. 'PAT001'", min_length=1)
    response_format: ResponseFormat = _FMT


class SearchPatientsInput(BaseModel):
    model_config = _CFG
    name: Optional[str] = Field(default=None, description="Partial name (case-insensitive)")
    blood_type: Optional[str] = Field(default=None, description="Exact blood type, e.g. 'A+', 'O-'")
    assigned_doctor_id: Optional[str] = Field(default=None, description="Filter by assigned doctor ID")
    response_format: ResponseFormat = _FMT


class ListPatientsInput(BaseModel):
    model_config = _CFG
    admitted_only: Optional[bool] = Field(
        default=None, description="True=admitted, False=outpatients, None=all"
    )
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    response_format: ResponseFormat = _FMT


class DoctorIdInput(BaseModel):
    model_config = _CFG
    doctor_id: str = Field(..., description="Doctor ID, e.g. 'DOC001'", min_length=1)
    response_format: ResponseFormat = _FMT


class SearchDoctorsInput(BaseModel):
    model_config = _CFG
    name: Optional[str] = Field(default=None, description="Partial name (case-insensitive)")
    specialization: Optional[str] = Field(default=None, description="Partial specialization match")
    department_id: Optional[str] = Field(default=None, description="Filter by department ID")
    response_format: ResponseFormat = _FMT


class ListDoctorsInput(BaseModel):
    model_config = _CFG
    department_id: Optional[str] = Field(default=None, description="Filter by department ID")
    response_format: ResponseFormat = _FMT


class DoctorScheduleInput(BaseModel):
    model_config = _CFG
    doctor_id: str = Field(..., description="Doctor ID, e.g. 'DOC001'", min_length=1)
    response_format: ResponseFormat = _FMT


class CheckAvailabilityInput(BaseModel):
    model_config = _CFG
    doctor_id: str = Field(..., description="Doctor ID, e.g. 'DOC001'", min_length=1)
    day: str = Field(..., description="Day of week, e.g. 'Monday'", min_length=1)
    time: str = Field(..., description="Time in HH:MM format, e.g. '10:30'", pattern=r"^\d{2}:\d{2}$")


class ListAppointmentsInput(BaseModel):
    model_config = _CFG
    patient_id: Optional[str] = Field(default=None, description="Filter by patient ID")
    doctor_id: Optional[str] = Field(default=None, description="Filter by doctor ID")
    date: Optional[str] = Field(default=None, description="Filter by date prefix, e.g. '2026-04-14'")
    status: Optional[Literal["scheduled", "completed", "cancelled"]] = Field(default=None)
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    response_format: ResponseFormat = _FMT


class AppointmentIdInput(BaseModel):
    model_config = _CFG
    appointment_id: str = Field(..., description="Appointment ID, e.g. 'APT001'", min_length=1)
    response_format: ResponseFormat = _FMT


class BookAppointmentInput(BaseModel):
    model_config = _CFG
    patient_id: str = Field(..., description="Patient ID, e.g. 'PAT001'", min_length=1)
    doctor_id: str = Field(..., description="Doctor ID, e.g. 'DOC001'", min_length=1)
    datetime_str: str = Field(
        ..., description="Date and time in 'YYYY-MM-DD HH:MM' format", min_length=16
    )
    notes: Optional[str] = Field(default="", description="Optional notes")


class CancelAppointmentInput(BaseModel):
    model_config = _CFG
    appointment_id: str = Field(..., description="Appointment ID to cancel", min_length=1)


class DepartmentIdInput(BaseModel):
    model_config = _CFG
    department_id: str = Field(..., description="Department ID, e.g. 'DEPT001'", min_length=1)
    response_format: ResponseFormat = _FMT


class ListDepartmentsInput(BaseModel):
    model_config = _CFG
    response_format: ResponseFormat = _FMT


class PatientRecordsInput(BaseModel):
    model_config = _CFG
    patient_id: str = Field(..., description="Patient ID, e.g. 'PAT001'", min_length=1)
    response_format: ResponseFormat = _FMT


class AddMedicalRecordInput(BaseModel):
    model_config = _CFG
    patient_id: str = Field(..., description="Patient ID, e.g. 'PAT001'", min_length=1)
    doctor_id: str = Field(..., description="Doctor ID, e.g. 'DOC001'", min_length=1)
    date: str = Field(..., description="Date in YYYY-MM-DD format", pattern=r"^\d{4}-\d{2}-\d{2}$")
    diagnosis: str = Field(..., description="Diagnosis description", min_length=1, max_length=500)
    prescription: str = Field(..., description="Prescription details", min_length=1, max_length=500)
    notes: Optional[str] = Field(default="", description="Additional clinical notes")


# ── Patient tools ─────────────────────────────────────────────────────────────

@mcp.tool(
    name="hospital_get_patient",
    annotations={"title": "Get Patient by ID", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_get_patient(params: PatientIdInput) -> str:
    """Retrieve full profile of a hospital patient by their patient ID.

    Returns name, age, gender, blood type, contact, admission status,
    assigned doctor, and full diagnosis history.
    """
    with db.get_conn() as conn:
        patient = _fetch_patient(conn, params.patient_id)
        if not patient:
            return f"Error: Patient '{params.patient_id}' not found. Use hospital_list_patients to see valid IDs."
        if params.response_format == "json":
            return json.dumps(patient, indent=2)
        return f"# Patient Profile\n\n{_fmt_patient(patient, conn)}"


@mcp.tool(
    name="hospital_search_patients",
    annotations={"title": "Search Patients", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_search_patients(params: SearchPatientsInput) -> str:
    """Search patients by name (partial), blood type, or assigned doctor ID."""
    with db.get_conn() as conn:
        sql = "SELECT patient_id FROM patients WHERE 1=1"
        args: list = []
        if params.name:
            sql += " AND LOWER(name) LIKE ?"
            args.append(f"%{params.name.lower()}%")
        if params.blood_type:
            sql += " AND blood_type = ?"
            args.append(params.blood_type)
        if params.assigned_doctor_id:
            sql += " AND assigned_doctor_id = ?"
            args.append(params.assigned_doctor_id)

        ids = [r["patient_id"] for r in _rows(conn, sql, tuple(args))]
        if not ids:
            return "No patients found matching the given criteria."

        patients = [_fetch_patient(conn, pid) for pid in ids]

        if params.response_format == "json":
            return json.dumps(patients, indent=2)
        lines = [f"# Patient Search Results ({len(patients)} found)\n"]
        for p in patients:
            lines.append(_fmt_patient(p, conn))
        return "\n".join(lines)


@mcp.tool(
    name="hospital_list_patients",
    annotations={"title": "List Patients", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_list_patients(params: ListPatientsInput) -> str:
    """List all patients with optional admitted/outpatient filter and pagination."""
    with db.get_conn() as conn:
        sql = "SELECT patient_id FROM patients"
        args: list = []
        if params.admitted_only is True:
            sql += " WHERE admitted = 1"
        elif params.admitted_only is False:
            sql += " WHERE admitted = 0"

        all_ids = [r["patient_id"] for r in _rows(conn, sql, tuple(args))]
        total = len(all_ids)
        page_ids = all_ids[params.offset: params.offset + params.limit]
        has_more = total > params.offset + len(page_ids)

        patients = [_fetch_patient(conn, pid) for pid in page_ids]

        if params.response_format == "json":
            return json.dumps(
                {"total": total, "count": len(patients), "offset": params.offset,
                 "has_more": has_more, "patients": patients},
                indent=2,
            )
        label = "All" if params.admitted_only is None else ("Admitted" if params.admitted_only else "Outpatient")
        lines = [f"# {label} Patients ({total} total, showing {len(patients)})\n"]
        for p in patients:
            lines.append(_fmt_patient(p, conn))
        if has_more:
            lines.append(f"\n_More available — use offset={params.offset + len(patients)}_")
        return "\n".join(lines)


# ── Doctor tools ──────────────────────────────────────────────────────────────

@mcp.tool(
    name="hospital_get_doctor",
    annotations={"title": "Get Doctor by ID", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_get_doctor(params: DoctorIdInput) -> str:
    """Retrieve full profile of a doctor by their doctor ID."""
    with db.get_conn() as conn:
        doc = _fetch_doctor(conn, params.doctor_id)
        if not doc:
            return f"Error: Doctor '{params.doctor_id}' not found. Use hospital_list_doctors to see valid IDs."
        if params.response_format == "json":
            return json.dumps(doc, indent=2)
        return f"# Doctor Profile\n\n{_fmt_doctor(doc, conn)}"


@mcp.tool(
    name="hospital_search_doctors",
    annotations={"title": "Search Doctors", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_search_doctors(params: SearchDoctorsInput) -> str:
    """Search doctors by name (partial), specialization (partial), or department ID."""
    with db.get_conn() as conn:
        sql = "SELECT * FROM doctors WHERE 1=1"
        args: list = []
        if params.name:
            sql += " AND LOWER(name) LIKE ?"
            args.append(f"%{params.name.lower()}%")
        if params.specialization:
            sql += " AND LOWER(specialization) LIKE ?"
            args.append(f"%{params.specialization.lower()}%")
        if params.department_id:
            sql += " AND department_id = ?"
            args.append(params.department_id)

        doctors = _rows(conn, sql, tuple(args))
        if not doctors:
            return "No doctors found matching the given criteria."
        if params.response_format == "json":
            return json.dumps(doctors, indent=2)
        lines = [f"# Doctor Search Results ({len(doctors)} found)\n"]
        for d in doctors:
            lines.append(_fmt_doctor(d, conn))
        return "\n".join(lines)


@mcp.tool(
    name="hospital_list_doctors",
    annotations={"title": "List All Doctors", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_list_doctors(params: ListDoctorsInput) -> str:
    """List all doctors, optionally filtered by department ID."""
    with db.get_conn() as conn:
        if params.department_id:
            doctors = _rows(conn, "SELECT * FROM doctors WHERE department_id = ?", (params.department_id,))
        else:
            doctors = _rows(conn, "SELECT * FROM doctors")
        if not doctors:
            return "No doctors found."
        if params.response_format == "json":
            return json.dumps(doctors, indent=2)
        lines = [f"# Doctors ({len(doctors)} total)\n"]
        for d in doctors:
            lines.append(_fmt_doctor(d, conn))
        return "\n".join(lines)


# ── Schedule & availability tools ─────────────────────────────────────────────

@mcp.tool(
    name="hospital_get_doctor_schedule",
    annotations={"title": "Get Doctor's Weekly Schedule", "readOnlyHint": True,
                  "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
)
async def hospital_get_doctor_schedule(params: DoctorScheduleInput) -> str:
    """Return the weekly schedule (days and hours) for a specific doctor."""
    with db.get_conn() as conn:
        doc = _fetch_doctor(conn, params.doctor_id)
        if not doc:
            return f"Error: Doctor '{params.doctor_id}' not found."
        rows = _rows(conn, "SELECT * FROM doctor_schedules WHERE doctor_id = ?", (params.doctor_id,))
        if params.response_format == "json":
            return json.dumps({"doctor_id": params.doctor_id, "doctor_name": doc["name"], "schedule": rows}, indent=2)
        return (
            f"# Schedule — {doc['name']}\n"
            f"_{doc['specialization']} · {_dept_name(conn, doc['department_id'])}_\n\n"
            + _fmt_schedule(rows)
        )


@mcp.tool(
    name="hospital_check_availability",
    annotations={"title": "Check Doctor Availability", "readOnlyHint": True,
                  "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
)
async def hospital_check_availability(params: CheckAvailabilityInput) -> str:
    """Check whether a doctor is available on a given day and time (HH:MM)."""
    with db.get_conn() as conn:
        doc = _fetch_doctor(conn, params.doctor_id)
        if not doc:
            return f"Error: Doctor '{params.doctor_id}' not found."

        day_cap = params.day.capitalize()
        slots = _rows(
            conn,
            "SELECT * FROM doctor_schedules WHERE doctor_id = ? AND day = ?",
            (params.doctor_id, day_cap),
        )
        if not slots:
            return (
                f"{doc['name']} does not work on {day_cap}. "
                f"Use hospital_get_doctor_schedule to see their working days."
            )
        for s in slots:
            if s["available"] and _time_in_slot(params.time, s["start_time"], s["end_time"]):
                return (
                    f"✓ {doc['name']} is **available** on {day_cap} at {params.time}.\n"
                    f"  Slot: {s['start_time']} – {s['end_time']}"
                )
        hours = ", ".join(f"{s['start_time']}–{s['end_time']}" for s in slots)
        return (
            f"✗ {doc['name']} is **not available** at {params.time} on {day_cap}.\n"
            f"  Working hours on {day_cap}: {hours}"
        )


# ── Appointment tools ─────────────────────────────────────────────────────────

@mcp.tool(
    name="hospital_list_appointments",
    annotations={"title": "List Appointments", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_list_appointments(params: ListAppointmentsInput) -> str:
    """List appointments with optional filters: patient, doctor, date prefix, status."""
    with db.get_conn() as conn:
        sql = "SELECT * FROM appointments WHERE 1=1"
        args: list = []
        if params.patient_id:
            sql += " AND patient_id = ?"
            args.append(params.patient_id)
        if params.doctor_id:
            sql += " AND doctor_id = ?"
            args.append(params.doctor_id)
        if params.date:
            sql += " AND datetime LIKE ?"
            args.append(f"{params.date}%")
        if params.status:
            sql += " AND status = ?"
            args.append(params.status)
        sql += " ORDER BY datetime"

        all_appts = _rows(conn, sql, tuple(args))
        total = len(all_appts)
        page = all_appts[params.offset: params.offset + params.limit]
        has_more = total > params.offset + len(page)

        if not page:
            return "No appointments found matching the given criteria."
        if params.response_format == "json":
            return json.dumps(
                {"total": total, "count": len(page), "offset": params.offset,
                 "has_more": has_more, "appointments": page},
                indent=2,
            )
        lines = [f"# Appointments ({total} total, showing {len(page)})\n"]
        for a in page:
            lines.append(_fmt_appointment(a, conn))
        if has_more:
            lines.append(f"\n_More available — use offset={params.offset + len(page)}_")
        return "\n".join(lines)


@mcp.tool(
    name="hospital_get_appointment",
    annotations={"title": "Get Appointment by ID", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_get_appointment(params: AppointmentIdInput) -> str:
    """Retrieve details of a specific appointment by its ID."""
    with db.get_conn() as conn:
        appt = _row(conn, "SELECT * FROM appointments WHERE appointment_id = ?", (params.appointment_id,))
        if not appt:
            return f"Error: Appointment '{params.appointment_id}' not found."
        if params.response_format == "json":
            return json.dumps(appt, indent=2)
        return f"# Appointment Details\n\n{_fmt_appointment(appt, conn)}"


@mcp.tool(
    name="hospital_book_appointment",
    annotations={"title": "Book an Appointment", "readOnlyHint": False, "destructiveHint": False,
                  "idempotentHint": False, "openWorldHint": False},
)
async def hospital_book_appointment(params: BookAppointmentInput) -> str:
    """Book a new appointment between a patient and a doctor.

    Validates that the patient and doctor exist, and that the doctor's
    schedule covers the requested day and time before creating the record.
    """
    with db.get_conn() as conn:
        if not _fetch_patient(conn, params.patient_id):
            return f"Error: Patient '{params.patient_id}' not found."
        doc = _fetch_doctor(conn, params.doctor_id)
        if not doc:
            return f"Error: Doctor '{params.doctor_id}' not found."

        try:
            dt = datetime.strptime(params.datetime_str, "%Y-%m-%d %H:%M")
        except ValueError:
            return "Error: datetime_str must be in 'YYYY-MM-DD HH:MM' format, e.g. '2026-04-21 10:00'."

        day_name = dt.strftime("%A")
        time_str = dt.strftime("%H:%M")

        slots = _rows(
            conn,
            "SELECT * FROM doctor_schedules WHERE doctor_id = ? AND day = ?",
            (params.doctor_id, day_name),
        )
        if not slots:
            return (
                f"Error: {doc['name']} does not work on {day_name}. "
                f"Use hospital_get_doctor_schedule to see their availability."
            )
        slot = next(
            (s for s in slots if s["available"] and _time_in_slot(time_str, s["start_time"], s["end_time"])),
            None,
        )
        if not slot:
            hours = ", ".join(f"{s['start_time']}–{s['end_time']}" for s in slots)
            return f"Error: {doc['name']} is not available at {time_str} on {day_name}. Hours: {hours}."

        appt_id = _next_appointment_id(conn)
        conn.execute(
            "INSERT INTO appointments VALUES (?,?,?,?,?,?)",
            (appt_id, params.patient_id, params.doctor_id, params.datetime_str, "scheduled", params.notes or ""),
        )

        return (
            f"✓ Appointment booked successfully!\n\n"
            f"- **ID**: {appt_id}\n"
            f"- **Patient**: {_patient_name(conn, params.patient_id)}\n"
            f"- **Doctor**: {doc['name']}\n"
            f"- **Date/Time**: {params.datetime_str}\n"
            f"- **Notes**: {params.notes or '—'}\n"
        )


@mcp.tool(
    name="hospital_cancel_appointment",
    annotations={"title": "Cancel an Appointment", "readOnlyHint": False, "destructiveHint": True,
                  "idempotentHint": False, "openWorldHint": False},
)
async def hospital_cancel_appointment(params: CancelAppointmentInput) -> str:
    """Cancel an existing scheduled appointment. Only 'scheduled' appointments can be cancelled."""
    with db.get_conn() as conn:
        appt = _row(conn, "SELECT * FROM appointments WHERE appointment_id = ?", (params.appointment_id,))
        if not appt:
            return f"Error: Appointment '{params.appointment_id}' not found."
        if appt["status"] == "cancelled":
            return f"Appointment {params.appointment_id} is already cancelled."
        if appt["status"] == "completed":
            return f"Error: Cannot cancel a completed appointment ({params.appointment_id})."

        conn.execute(
            "UPDATE appointments SET status = 'cancelled' WHERE appointment_id = ?",
            (params.appointment_id,),
        )
        return (
            f"✓ Appointment {params.appointment_id} cancelled.\n"
            f"- **Patient**: {_patient_name(conn, appt['patient_id'])}\n"
            f"- **Doctor**: {_doctor_name(conn, appt['doctor_id'])}\n"
            f"- **Was scheduled for**: {appt['datetime']}\n"
        )


# ── Department tools ──────────────────────────────────────────────────────────

@mcp.tool(
    name="hospital_list_departments",
    annotations={"title": "List All Departments", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_list_departments(params: ListDepartmentsInput) -> str:
    """List all hospital departments with floor number and head of department."""
    with db.get_conn() as conn:
        depts = _rows(conn, "SELECT * FROM departments")
        if params.response_format == "json":
            return json.dumps(depts, indent=2)
        lines = [f"# Hospital Departments ({len(depts)} total)\n"]
        for d in depts:
            lines.append(
                f"## {d['name']} ({d['department_id']})\n"
                f"- **Floor**: {d['floor']}\n"
                f"- **Head**: {_doctor_name(conn, d['head_doctor_id'])} ({d['head_doctor_id']})\n"
            )
        return "\n".join(lines)


@mcp.tool(
    name="hospital_get_department",
    annotations={"title": "Get Department Details", "readOnlyHint": True, "destructiveHint": False,
                  "idempotentHint": True, "openWorldHint": False},
)
async def hospital_get_department(params: DepartmentIdInput) -> str:
    """Get a department's info plus the list of all doctors assigned to it."""
    with db.get_conn() as conn:
        dept = _row(conn, "SELECT * FROM departments WHERE department_id = ?", (params.department_id,))
        if not dept:
            return f"Error: Department '{params.department_id}' not found. Use hospital_list_departments."
        doctors = _rows(conn, "SELECT * FROM doctors WHERE department_id = ?", (params.department_id,))
        if params.response_format == "json":
            return json.dumps({"department": dept, "doctors": doctors}, indent=2)
        lines = [
            f"# {dept['name']} ({dept['department_id']})",
            f"- **Floor**: {dept['floor']}",
            f"- **Head**: {_doctor_name(conn, dept['head_doctor_id'])} ({dept['head_doctor_id']})",
            f"\n## Doctors in this Department ({len(doctors)})\n",
        ]
        for d in doctors:
            lines.append(_fmt_doctor(d, conn))
        return "\n".join(lines)


# ── Medical record tools ──────────────────────────────────────────────────────

@mcp.tool(
    name="hospital_get_patient_records",
    annotations={"title": "Get Patient Medical Records", "readOnlyHint": True,
                  "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
)
async def hospital_get_patient_records(params: PatientRecordsInput) -> str:
    """Retrieve all medical records (diagnoses, prescriptions, notes) for a patient, newest first."""
    with db.get_conn() as conn:
        if not _fetch_patient(conn, params.patient_id):
            return f"Error: Patient '{params.patient_id}' not found."
        records = _rows(
            conn,
            "SELECT * FROM medical_records WHERE patient_id = ? ORDER BY date DESC",
            (params.patient_id,),
        )
        if not records:
            return f"No medical records found for patient {params.patient_id}."
        if params.response_format == "json":
            return json.dumps(records, indent=2)
        name = _patient_name(conn, params.patient_id)
        lines = [f"# Medical Records — {name} ({len(records)} records)\n"]
        for r in records:
            lines.append(
                f"## {r['date']} — {r['record_id']}\n"
                f"- **Doctor**: {_doctor_name(conn, r['doctor_id'])}\n"
                f"- **Diagnosis**: {r['diagnosis']}\n"
                f"- **Prescription**: {r['prescription']}\n"
                f"- **Notes**: {r['notes'] or '—'}\n"
            )
        return "\n".join(lines)


@mcp.tool(
    name="hospital_add_medical_record",
    annotations={"title": "Add Medical Record", "readOnlyHint": False, "destructiveHint": False,
                  "idempotentHint": False, "openWorldHint": False},
)
async def hospital_add_medical_record(params: AddMedicalRecordInput) -> str:
    """Add a new medical record (diagnosis + prescription) for a patient."""
    with db.get_conn() as conn:
        if not _fetch_patient(conn, params.patient_id):
            return f"Error: Patient '{params.patient_id}' not found."
        if not _fetch_doctor(conn, params.doctor_id):
            return f"Error: Doctor '{params.doctor_id}' not found."

        rec_id = _next_record_id(conn)
        conn.execute(
            "INSERT INTO medical_records VALUES (?,?,?,?,?,?,?)",
            (rec_id, params.patient_id, params.doctor_id, params.date,
             params.diagnosis, params.prescription, params.notes or ""),
        )
        return (
            f"✓ Medical record added!\n\n"
            f"- **Record ID**: {rec_id}\n"
            f"- **Patient**: {_patient_name(conn, params.patient_id)}\n"
            f"- **Doctor**: {_doctor_name(conn, params.doctor_id)}\n"
            f"- **Date**: {params.date}\n"
            f"- **Diagnosis**: {params.diagnosis}\n"
            f"- **Prescription**: {params.prescription}\n"
            f"- **Notes**: {params.notes or '—'}\n"
        )


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    if "--stdio" in sys.argv:
        mcp.run(transport="stdio")
    else:
        import uvicorn
        print("Starting Hospital MCP Server on http://0.0.0.0:8001")
        uvicorn.run(mcp.streamable_http_app(), host="0.0.0.0", port=8001)
