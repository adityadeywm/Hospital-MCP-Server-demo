# Hospital MCP Server

A demo [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server for a hospital domain, built with **FastMCP** (Python) and backed by **SQLite**. Exposes 16 tools covering patients, doctors, schedules, appointments, departments, and medical records — usable from Claude Desktop, Claude Code CLI, or any MCP-compatible client.

---

## Features

- 16 MCP tools across 6 hospital domains
- SQLite database (auto-created and seeded on first run)
- Dual transport: **stdio** (local) and **streamable HTTP** (remote via ngrok)
- OAuth 2.0 discovery endpoints for Claude web compatibility
- Fully typed inputs via Pydantic v2

---

## Project Structure

```
MCP-server-demo/
├── hospital_mcp.py   # FastMCP server — all 16 tool definitions + OAuth routes
├── db.py             # SQLite schema, seed data, connection helper
├── auth.py           # Demo OAuth 2.0 provider (in-memory, auto-approve)
├── data.py           # Legacy in-memory data (superseded by db.py)
├── hospital.db       # SQLite database (auto-generated, gitignored)
├── pyproject.toml    # uv project config
└── requirements.txt  # pip-compatible dependency list
```

---

## Prerequisites

| Tool | Purpose |
|---|---|
| [Python 3.13+](https://python.org) | Runtime |
| [uv](https://docs.astral.sh/uv/) | Package manager |
| [ngrok](https://ngrok.com) | Expose server publicly (optional) |

---

## Installation

```bash
# Clone the repo
git clone https://github.com/AditHash/MCP-server-demo.git
cd MCP-server-demo

# Install dependencies
uv sync
```

---

## Running the Server

### Mode 1 — stdio (Claude Desktop / Claude Code CLI)

No extra setup needed. The server is spawned automatically by the MCP client.

```bash
uv run python hospital_mcp.py --stdio
```

### Mode 2 — HTTP (remote access via ngrok)

```bash
# Terminal 1: start the server
SERVER_URL=https://your-ngrok-url.ngrok-free.app uv run python hospital_mcp.py

# Terminal 2: expose it publicly
ngrok http 8001
```

Server runs on `http://0.0.0.0:8001`. The MCP endpoint is at `/mcp`.

---

## Connecting to Claude

### Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "hospital": {
      "command": "C:\\path\\to\\uv.exe",
      "args": [
        "run",
        "--project", "C:\\path\\to\\MCP-server-demo",
        "python", "C:\\path\\to\\MCP-server-demo\\hospital_mcp.py",
        "--stdio"
      ]
    }
  }
}
```

Fully quit and reopen Claude Desktop. The hospital connector will appear under **Connectors**.

### Claude Code CLI

```bash
claude mcp add --scope user hospital -- \
  /path/to/uv run --project /path/to/MCP-server-demo \
  python /path/to/MCP-server-demo/hospital_mcp.py --stdio
```

### Claude Web (via ngrok)

1. Start server with `SERVER_URL` set (see Mode 2 above)
2. Run `ngrok http 8001`
3. Go to **claude.ai → Settings → Integrations → Add connector**
4. Paste: `https://your-ngrok-url.ngrok-free.app/mcp`

> **Note:** Claude web requires OAuth 2.0 discovery. The server serves `/.well-known/oauth-protected-resource` and `/.well-known/oauth-authorization-server` for compatibility. The `/mcp` endpoint is unauthenticated for demo purposes.

---

## Available Tools (16)

### Patients
| Tool | Description |
|---|---|
| `hospital_get_patient` | Get full patient profile by ID |
| `hospital_search_patients` | Search by name, blood type, or assigned doctor |
| `hospital_list_patients` | List all patients (filter: admitted / outpatient) |

### Doctors
| Tool | Description |
|---|---|
| `hospital_get_doctor` | Get doctor profile by ID |
| `hospital_search_doctors` | Search by name, specialization, or department |
| `hospital_list_doctors` | List all doctors (filter by department) |

### Schedule & Availability
| Tool | Description |
|---|---|
| `hospital_get_doctor_schedule` | Get weekly schedule for a doctor |
| `hospital_check_availability` | Check if a doctor is available on a given day & time |

### Appointments
| Tool | Description |
|---|---|
| `hospital_list_appointments` | List appointments (filter by patient/doctor/date/status) |
| `hospital_get_appointment` | Get single appointment by ID |
| `hospital_book_appointment` | Book a new appointment (validates schedule) |
| `hospital_cancel_appointment` | Cancel a scheduled appointment |

### Departments
| Tool | Description |
|---|---|
| `hospital_list_departments` | List all departments |
| `hospital_get_department` | Get department details + doctors in it |

### Medical Records
| Tool | Description |
|---|---|
| `hospital_get_patient_records` | Get all medical records for a patient |
| `hospital_add_medical_record` | Add a new diagnosis/prescription record |

---

## Seed Data

The database is auto-seeded on first run with:

| Entity | Count |
|---|---|
| Departments | 3 (Cardiology, Neurology, Orthopedics) |
| Doctors | 5 |
| Patients | 10 (4 admitted, 6 outpatient) |
| Schedule slots | 17 |
| Appointments | 6 |
| Medical records | 3 |

---

## Example Prompts

```
"List all admitted patients"
"Is Dr. Arjun Sharma available on Monday at 10am?"
"Show me Dr. Priya Mehta's weekly schedule"
"Book an appointment for PAT003 with DOC004 on 2026-04-21 at 15:00"
"Get all medical records for patient PAT001"
"Which doctors work in the Cardiology department?"
```

---

## Checklist

### Done ✅

- [x] FastMCP server with 16 tools
- [x] SQLite database with schema + seed data
- [x] Dual transport: stdio and streamable HTTP
- [x] Pydantic v2 input validation on all tools
- [x] Pagination support on list tools
- [x] Both `markdown` and `json` response formats
- [x] Tool annotations (readOnly, destructive, idempotent hints)
- [x] OAuth 2.0 discovery endpoints (for Claude web)
- [x] Demo OAuth provider (auto-approve, in-memory)
- [x] Connected to Claude Desktop ✓
- [x] Connected to Claude Code CLI (stdio) ✓
- [x] Exposed via ngrok (HTTP) ✓
- [x] `.gitignore` configured

### Remaining / Future Improvements 🔲

- [ ] **MCP Resources** — expose patient/doctor data as URI resources (`hospital://patient/PAT001`) so clients can attach them as context directly
- [ ] **MCP Prompts** — add pre-built prompt templates (e.g. `/summarize-patient`, `/find-available-doctor`) as slash commands in Claude Desktop
- [ ] **Lifespan management** — share a single SQLite connection across all requests instead of open/close per tool call
- [ ] **Context injection** — add `ctx.info()` logging and `ctx.report_progress()` for long operations
- [ ] **Real OAuth 2.0** — replace demo auto-approve provider with a proper auth flow (required for production Claude web)
- [ ] **Bearer token protection** — add API key auth for the HTTP endpoint
- [ ] **Docker** — containerize for easy one-command deployment
- [ ] **Cloud deployment** — host on Railway / Fly.io / Render instead of relying on ngrok
- [ ] **Write/update tools** — `update_patient`, `update_doctor`, `discharge_patient`
- [ ] **Tests** — unit tests for all 16 tools

---

## Tech Stack

- [FastMCP](https://github.com/modelcontextprotocol/python-sdk) — MCP server framework
- [SQLite](https://sqlite.org) (stdlib `sqlite3`) — database
- [Pydantic v2](https://docs.pydantic.dev) — input validation
- [uvicorn](https://www.uvicorn.org) — ASGI server for HTTP mode
- [uv](https://docs.astral.sh/uv/) — package management
- [ngrok](https://ngrok.com) — tunneling

---

## License

MIT
