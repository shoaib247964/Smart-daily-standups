# 📋 Daily Standup App

> **An AI-powered standup tracker** that takes your raw, unpolished daily notes, structures them with GPT, persists them to Supabase, and serves a clean scrollable history feed — all in a single lightweight Flask + vanilla JS stack.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=flat-square&logo=flask&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-412991?style=flat-square&logo=openai&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-Postgres-3ECF8E?style=flat-square&logo=supabase&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

---

## Table of Contents

1. [What This Project Does](#1-what-this-project-does)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Tech Stack & Why Each Piece Exists](#3-tech-stack--why-each-piece-exists)
4. [Project Structure](#4-project-structure)
5. [How a Request Flows End-to-End](#5-how-a-request-flows-end-to-end)
6. [API Layer — Request & Response Lifecycle](#6-api-layer--request--response-lifecycle)
7. [AI Formatting Pipeline](#7-ai-formatting-pipeline)
8. [Supabase — Schema, Storage & Retrieval](#8-supabase--schema-storage--retrieval)
9. [History Feed — Read Path](#9-history-feed--read-path)
10. [Environment Variables](#10-environment-variables)
11. [Local Setup & Running](#11-local-setup--running)
12. [API Reference](#12-api-reference)
13. [Testing Guide](#13-testing-guide)
14. [Common Errors & Fixes](#14-common-errors--fixes)
15. [Contributing](#15-contributing)

---

## 1. What This Project Does

Most standup tools either require too much structure upfront or produce a wall of unformatted text no one reads. This app sits in the middle: **you write naturally, the AI structures it for you.**

The three core user actions are:

| Block | What you write | Example |
|---|---|---|
| **Did** | What you completed | `Implemented Flask API and connected frontend submit flow.` |
| **Will do** | What you're planning today | `Test end-to-end flow and polish UI; add better error handling.` |
| **Blockers** | What's in your way (or nothing) | `No blockers.` or `Waiting on API key from DevOps.` |

Once submitted:

- The backend **validates** the input (did + will_do are required; blockers default to "None").
- The **OpenAI service** re-formats your raw text into a clean, professional JSON structure.
- The structured entry is **persisted to Supabase** (Postgres under the hood).
- The frontend **reloads the history feed** — your new entry appears at the top.

---

## 2. High-Level Architecture

The system is composed of four distinct layers. Each layer has a single responsibility and communicates only with its immediate neighbor.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CLIENT (Browser)                             │
│                                                                     │
│   ┌──────────────────────────┐    ┌──────────────────────────────┐  │
│   │   Standup Form (HTML)    │    │   History Feed (HTML + JS)   │  │
│   │   app.js handles events  │    │   Renders GET response       │  │
│   └────────────┬─────────────┘    └──────────────────────────────┘  │
└────────────────│──────────────────────────────────────────────────┘
                 │  POST /api/standups          ▲ GET /api/standups
                 ▼                              │
┌─────────────────────────────────────────────────────────────────────┐
│                     FLASK BACKEND (app.py)                          │
│                                                                     │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │  Route: POST /api/standups                                   │  │
│   │  1. Parse & validate JSON body                               │  │
│   │  2. Call AI service → get structured output                  │  │
│   │  3. Call Supabase service → persist row                      │  │
│   │  4. Return 201 + saved record                                │  │
│   └──────────────────────────────────────────────────────────────┘  │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │  Route: GET /api/standups                                    │  │
│   │  1. Query Supabase → fetch all rows ordered by created_at   │  │
│   │  2. Return 200 + JSON array                                  │  │
│   └──────────────────────────────────────────────────────────────┘  │
└────────────────┬──────────────────────────────────────────────────┘
                 │                              │
      ┌──────────▼──────────┐       ┌───────────▼──────────────┐
      │  OPENAI API          │       │  SUPABASE (Postgres)      │
      │  (ai_service.py)     │       │  (standup_store.py)       │
      │                      │       │                           │
      │  GPT-4o receives     │       │  standups table           │
      │  raw text → returns  │       │  id, did, will_do,        │
      │  structured JSON     │       │  blockers, summary,       │
      │                      │       │  created_at               │
      └──────────────────────┘       └───────────────────────────┘
```

**Key design decisions:**

- The Flask backend is the **single source of trust** — the browser never talks to OpenAI or Supabase directly. This keeps API keys server-side and gives you a clean place to add auth later.
- The AI service is **stateless and swappable** — `ai_service.py` is a thin adapter. You could replace OpenAI with any LLM provider by implementing the same interface.
- Supabase acts as both the **database and the REST layer** — we call it via the `supabase-py` SDK, not raw SQL, which means connection pooling, auth, and row-level security are all available without extra infra.

---

## 3. Tech Stack & Why Each Piece Exists

| Layer | Technology | Why this choice |
|---|---|---|
| Frontend | Vanilla JS + HTML | Zero build step, instant iteration. No React overhead for what is fundamentally a form + list. |
| Backend | Flask 3.x | Lightweight, synchronous, easy to read. Perfect for a small API surface (2 routes). FastAPI would work too but adds async complexity without benefit here. |
| AI | OpenAI GPT-4o | Reliable structured output via JSON mode. The model is instructed to return a fixed schema, making parsing deterministic. |
| Database | Supabase (Postgres) | Managed Postgres with a Python SDK, REST API, and a great dashboard. No need to run your own DB for a project at this scale. |
| ORM/Client | `supabase-py` | Official Python client. Handles auth headers, retries, and connection management automatically. |
| Config | `python-dotenv` | Keeps secrets out of source control. Standard practice. |

---

## 4. Project Structure

```
Assessment/
│
├── app.py                      # Flask application — routes + wiring
│
├── services/
│   ├── ai_service.py           # OpenAI adapter — formats raw standup text
│   └── standup_store.py        # Supabase adapter — read/write standups table
│
├── static/
│   ├── app.js                  # Browser logic — form submit, history render
│   └── style.css               # UI styles
│
├── templates/
│   └── index.html              # Single-page shell
│
├── .env                        # Local secrets (never commit this)
├── .env.example                # Template for onboarding new devs
├── requirements.txt            # Python dependencies
└── README.md                   # You are here
```

**Dependency graph between modules:**

```
app.py
  ├── imports → services/ai_service.py
  │                 └── calls → OpenAI API (external)
  │
  └── imports → services/standup_store.py
                    └── calls → Supabase API (external)

static/app.js
  └── calls → app.py  (HTTP: POST /api/standups, GET /api/standups)
```

No circular imports. No shared mutable state between services. Each file does exactly one thing.

---

## 5. How a Request Flows End-to-End

This is the complete write path — from the user clicking "Generate and Save" to the history feed updating.

```
USER FILLS FORM
      │
      │  [app.js]
      │  Reads form values:
      │    { did: "...", will_do: "...", blockers: "..." }
      │
      ▼
JAVASCRIPT BUILDS FETCH REQUEST
      │
      │  POST /api/standups
      │  Content-Type: application/json
      │  Body: { "did": "...", "will_do": "...", "blockers": "..." }
      │
      ▼
FLASK ROUTE — app.py  →  POST /api/standups
      │
      ├─► VALIDATION CHECK
      │     did present?      → NO  → return 400 { "error": "did is required" }
      │     will_do present?  → NO  → return 400 { "error": "will_do is required" }
      │     ✓ Both present    → continue
      │
      ├─► CALL AI SERVICE
      │     ai_service.py
      │     OpenAIStandupFormatter.format_update(did, will_do, blockers)
      │     → sends raw text to GPT-4o
      │     → receives structured JSON:
      │         {
      │           "did":      "Implemented Flask API...",
      │           "will_do":  "Test end-to-end flow...",
      │           "blockers": "No blockers.",
      │           "summary":  "Completed API implementation. Plan to test..."
      │         }
      │
      ├─► CALL SUPABASE SERVICE
      │     standup_store.py
      │     SupabaseStandupStore.save_standup(formatted_data)
      │     → INSERT INTO standups (...) VALUES (...)
      │     → Supabase returns saved row with generated id + created_at
      │
      └─► RETURN RESPONSE
            HTTP 201 Created
            Body: { "id": "uuid", "did": "...", ..., "created_at": "..." }

JAVASCRIPT RECEIVES 201
      │
      │  [app.js]
      │  Shows success message
      │  Calls loadHistory()
      │
      ▼
JAVASCRIPT FIRES SECOND REQUEST
      │
      │  GET /api/standups
      │
      ▼
FLASK ROUTE — app.py  →  GET /api/standups
      │
      └─► QUERY SUPABASE
            SELECT * FROM standups ORDER BY created_at DESC
            → returns array of all entries

JAVASCRIPT RENDERS HISTORY FEED
      Newest entry at top
      All previous entries below
      Persistent on page refresh (data lives in Supabase, not memory)
```

---

## 6. API Layer — Request & Response Lifecycle

The backend exposes exactly two HTTP endpoints. Here is how each one works internally.

### POST /api/standups — Write path

```
                    ┌────────────────────────────────────────────┐
                    │           POST /api/standups               │
                    │                                            │
  Request Body ───► │  1. request.get_json()                     │
  {                 │     Parses Content-Type: application/json  │
    "did":    str,  │                                            │
    "will_do": str, │  2. Validate required fields               │
    "blockers": str │     if not did → 400 Bad Request           │
  }                 │     if not will_do → 400 Bad Request       │
                    │                                            │
                    │  3. formatter.format_update()              │
                    │     Passes raw strings to OpenAI           │
                    │     Receives structured dict back          │
                    │                                            │
                    │  4. store.save_standup()                   │
                    │     Inserts row into Supabase              │
                    │     Returns row with server-generated      │
                    │     id and created_at timestamp            │
                    │                                            │
                    │  5. jsonify(saved_row), 201                │
                    └────────────────────────────────────────────┘
```

**Success response (201):**
```json
{
  "id": "3f8a1b2c-...",
  "did": "Implemented Flask API and connected frontend submit flow.",
  "will_do": "Test end-to-end flow and polish UI.",
  "blockers": "No blockers.",
  "summary": "Completed API implementation. Today will focus on testing.",
  "created_at": "2025-04-25T10:32:11.000Z"
}
```

**Error response (400):**
```json
{
  "error": "did is required"
}
```

### GET /api/standups — Read path

```
                    ┌────────────────────────────────────────────┐
                    │           GET /api/standups                │
                    │                                            │
  No request body   │  1. store.get_all_standups()              │
                    │     SELECT * FROM standups                 │
                    │     ORDER BY created_at DESC               │
                    │                                            │
                    │  2. jsonify(rows), 200                     │
                    └────────────────────────────────────────────┘
```

**Success response (200):**
```json
[
  {
    "id": "3f8a1b2c-...",
    "did": "...",
    "will_do": "...",
    "blockers": "...",
    "summary": "...",
    "created_at": "2025-04-25T10:32:11.000Z"
  },
  { ... }
]
```

### HTTP status code reference

| Code | When it happens |
|---|---|
| `200 OK` | GET succeeded, array returned |
| `201 Created` | POST succeeded, row saved |
| `400 Bad Request` | Required field missing or invalid JSON |
| `500 Internal Server Error` | OpenAI key invalid / Supabase unreachable |

---

## 7. AI Formatting Pipeline

The AI service (`ai_service.py`) is a thin wrapper around the OpenAI Chat Completions API. Its only job is to take three raw strings and return a clean, consistently structured dictionary.

### How the prompt is constructed

```
SYSTEM PROMPT (instructs the model on its role):
┌──────────────────────────────────────────────────────────────────┐
│  You are a professional standup formatter.                       │
│  Given three raw text inputs (did, will_do, blockers),          │
│  return ONLY a valid JSON object with exactly these keys:        │
│  did, will_do, blockers, summary.                               │
│  Do not add any extra text or markdown. Return raw JSON only.   │
└──────────────────────────────────────────────────────────────────┘

USER MESSAGE (the actual standup content):
┌──────────────────────────────────────────────────────────────────┐
│  did:      "implemented flask api and connected frontend"        │
│  will_do:  "test flow and fix some bugs and maybe clean ui"      │
│  blockers: ""                                                    │
└──────────────────────────────────────────────────────────────────┘
```

### What the model does with it

```
RAW INPUT                           STRUCTURED OUTPUT
─────────────────────               ───────────────────────────────────
did:                                "did":
"implemented flask api              "Implemented Flask API and
and connected frontend"       ───►  connected frontend submit flow."

will_do:                            "will_do":
"test flow and fix some             "Test end-to-end flow, resolve
bugs and maybe clean ui"      ───►  outstanding bugs, and clean up UI."

blockers:                           "blockers":
""                            ───►  "No blockers."

                                    "summary":
                              ───►  "Completed API implementation and
                                    frontend wiring. Today focuses on
                                    testing and polish."
```

### Why JSON mode is critical

The model is called with `response_format={"type": "json_object"}`. This forces the API to only return parseable JSON — no preamble, no markdown code fences, no "Sure! Here is your standup:". Without this setting, the output is unreliable and parsing can fail silently.

### Error handling in the AI layer

```
try:
    response = openai_client.chat.completions.create(...)
    parsed   = json.loads(response.choices[0].message.content)
    return parsed
except json.JSONDecodeError:
    # Model returned invalid JSON despite json_object mode
    # Fall back to returning raw input unchanged
    ...
except openai.AuthenticationError:
    # API key is wrong or revoked → propagates as 500
    raise
```

---

## 8. Supabase — Schema, Storage & Retrieval

### Table schema

The application uses a single table called `standups`. Run this migration in your Supabase SQL editor:

```sql
CREATE TABLE standups (
  id         UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
  did        TEXT         NOT NULL,
  will_do    TEXT         NOT NULL,
  blockers   TEXT         NOT NULL DEFAULT 'No blockers.',
  summary    TEXT,
  created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Orders history feed correctly (newest first)
CREATE INDEX standups_created_at_idx ON standups (created_at DESC);
```

### How the Supabase client is initialized

```
Application Start
      │
      ▼
standup_store.py loads on import
      │
      ▼
SupabaseStandupStore.__init__()
      │
      ├── SUPABASE_URL  ← from os.environ (loaded by python-dotenv)
      ├── SUPABASE_KEY  ← from os.environ
      │
      ▼
supabase.create_client(url, key)
      │
      └── Returns authenticated client instance
          Stored as self.client
          Reused for all operations (connection pooled internally)
```

### Write operation — how save_standup() works

```
PYTHON DICT (from AI service)
{
  "did":      "Implemented Flask API...",
  "will_do":  "Test end-to-end flow...",
  "blockers": "No blockers.",
  "summary":  "Completed API implementation..."
}
      │
      ▼
self.client
  .table("standups")         ← target table
  .insert(data_dict)         ← INSERT INTO standups VALUES (...)
  .execute()                 ← sends HTTP request to Supabase REST API
      │
      ▼
Supabase REST API
      │
      ├── Adds server-generated id (UUID)
      ├── Adds server-generated created_at (current UTC timestamp)
      └── Returns the full inserted row
      │
      ▼
response.data[0]             ← the saved row, returned to Flask route
```

### Read operation — how get_all_standups() works

```
self.client
  .table("standups")
  .select("*")               ← SELECT *
  .order("created_at",       ← ORDER BY created_at DESC
         desc=True)
  .execute()
      │
      ▼
response.data                ← list of dicts, newest first
      │
      ▼
jsonify(response.data)       ← serialized to JSON, sent to browser
```

### Data flow diagram — write path through Supabase

```
Flask backend
    │
    │  HTTPS POST to:
    │  https://<project>.supabase.co/rest/v1/standups
    │
    │  Headers:
    │    apikey: <SUPABASE_KEY>
    │    Authorization: Bearer <SUPABASE_KEY>
    │    Content-Type: application/json
    │    Prefer: return=representation
    │
    │  Body:
    │    { "did": "...", "will_do": "...", ... }
    │
    ▼
Supabase REST API (PostgREST)
    │
    ▼
Postgres Database
    │
    │  INSERT INTO standups (did, will_do, blockers, summary)
    │  VALUES ($1, $2, $3, $4)
    │  RETURNING *;
    │
    ▼
Response: 201 Created
    {
      "id": "uuid",
      "did": "...",
      "will_do": "...",
      "blockers": "...",
      "summary": "...",
      "created_at": "2025-04-25T..."
    }
    │
    ▼
Flask route returns this to browser
```

---

## 9. History Feed — Read Path

After every successful save, the frontend fires a second request to reload the history feed. Here is exactly what happens:

```
FRONTEND — app.js
      │
      │  fetch("GET /api/standups")
      │
      ▼
FLASK ROUTE
      │
      │  store.get_all_standups()
      │  → Supabase SELECT * ORDER BY created_at DESC
      │
      ▼
RESPONSE [ { entry1 }, { entry2 }, ... ]
      │
      ▼
JAVASCRIPT RENDERS FEED
      │
      ├── Clears existing list
      ├── For each entry:
      │     Creates a card element
      │     Populates: did / will_do / blockers / summary / timestamp
      │     Appends to DOM
      │
      └── First card = most recent entry (always at top)
```

**Persistence guarantee:** The history feed never relies on in-memory state. Every page refresh fires `GET /api/standups` fresh, meaning data persists across browser tabs, devices, and server restarts — as long as Supabase is up.

---

## 10. Environment Variables

Create a `.env` file in the project root. **Never commit this file.**

```bash
# .env

# OpenAI — get from https://platform.openai.com/api-keys
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Supabase — get from your project dashboard → Settings → API
SUPABASE_URL=https://<your-project-ref>.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Flask
FLASK_ENV=development
FLASK_DEBUG=1
```

Copy `.env.example` to `.env` and fill in real values. The app will fail to start if any of the three service keys are missing.

---

## 11. Local Setup & Running

### Prerequisites

- Python 3.11+
- A Supabase project (free tier is fine)
- An OpenAI API key with GPT-4o access

### Step-by-step

```bash
# 1. Clone the repository
git clone https://github.com/your-username/standup-app.git
cd standup-app

# 2. Create a Python virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env
# Open .env and fill in OPENAI_API_KEY, SUPABASE_URL, SUPABASE_KEY

# 5. Run the Supabase migration
# Paste the CREATE TABLE statement from Section 8 into your
# Supabase project → SQL Editor → New query → Run

# 6. Start the server
python app.py
# Server runs on http://127.0.0.1:5000
```

### Verifying the setup

```bash
# Health check — should return an empty array (no standups yet)
curl http://127.0.0.1:5000/api/standups

# Test the write path
curl -X POST http://127.0.0.1:5000/api/standups \
  -H "Content-Type: application/json" \
  -d '{"did":"Setup the project","will_do":"Write tests","blockers":"None"}'

# Should return 201 with the saved row including id and created_at
```

---

## 12. API Reference

### POST `/api/standups`

Creates a new standup entry. The raw input is formatted by OpenAI before storage.

**Request**

```
POST /api/standups
Content-Type: application/json
```

```json
{
  "did":      "string — required. What you completed.",
  "will_do":  "string — required. What you plan to do today.",
  "blockers": "string — optional. Defaults to 'No blockers.' if empty or absent."
}
```

**Responses**

| Status | Meaning | Body |
|---|---|---|
| `201` | Entry saved | Full standup object with `id` and `created_at` |
| `400` | `did` or `will_do` missing | `{ "error": "did is required" }` |
| `500` | OpenAI or Supabase failure | `{ "error": "Internal server error" }` |

---

### GET `/api/standups`

Returns all standup entries, ordered newest first.

**Request**

```
GET /api/standups
```

No request body or query parameters required.

**Response**

```json
[
  {
    "id":         "3f8a1b2c-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
    "did":        "Implemented Flask API and connected frontend submit flow.",
    "will_do":    "Test end-to-end flow and polish UI; add better error handling.",
    "blockers":   "No blockers.",
    "summary":    "Completed API implementation. Today focuses on testing and polish.",
    "created_at": "2025-04-25T10:32:11.000000+00:00"
  }
]
```

---

## 13. Testing Guide

### A) Happy path — the full write cycle

1. Open `http://127.0.0.1:5000` in your browser.
2. Fill in all three blocks. Leave blockers empty to test the default.
3. Click **Generate and Save**.
4. **Expected:** Success message appears. History feed updates. New entry is at the top.
5. Refresh the page. **Expected:** The entry is still there (confirms DB persistence).

### B) Validation — required field enforcement

| Test | Action | Expected result |
|---|---|---|
| Empty `did` | Leave "What did you do?" blank, fill others | Error message: `did is required`. Nothing saved. |
| Empty `will_do` | Leave "What will you do?" blank, fill others | Error message: `will_do is required`. Nothing saved. |
| Empty `blockers` | Leave blockers blank, fill did + will_do | Entry saves successfully. Blockers defaults to `No blockers.` |

### C) AI quality check

After submitting, inspect the saved entry in the history feed and verify:

- Grammar and punctuation are clean.
- `did` reflects completed work (past tense).
- `will_do` reflects planned work (future tense or present tense plan).
- `summary` is a concise 1–2 sentence synthesis of the full standup.
- No hallucinated information — the AI should restructure, not invent.

### D) Database verification

Go to **Supabase Dashboard → Table Editor → standups**.

After each save, verify:
- A new row was inserted.
- `id` is a valid UUID.
- `created_at` is the correct UTC timestamp.
- All four text fields (`did`, `will_do`, `blockers`, `summary`) are populated.

### E) Persistence check

1. Submit an entry.
2. Fully close the browser.
3. Restart the Flask server (`Ctrl+C` then `python app.py` again).
4. Open `http://127.0.0.1:5000`.
5. **Expected:** All previous entries are visible. No data loss.

---

## 14. Common Errors & Fixes

### OpenAI 401 — Authentication error

```
openai.AuthenticationError: 401 Incorrect API key provided
```

**Cause:** The `OPENAI_API_KEY` in your `.env` is wrong, expired, or revoked.

**Fix:**
1. Go to [platform.openai.com/api-keys](https://platform.openai.com/api-keys).
2. Create a new secret key.
3. Replace the value in `.env`.
4. **Restart the Flask server** — `python-dotenv` reads `.env` at startup, not on every request.

---

### Supabase PGRST204 — Column does not exist

```
{'code': 'PGRST204', 'details': None, 'hint': None,
 'message': "Column 'summary' of relation 'standups' does not exist"}
```

**Cause:** The `standups` table was created without the `summary` column, or was created before you updated the schema.

**Fix:**
```sql
-- Run in Supabase SQL Editor
ALTER TABLE standups ADD COLUMN IF NOT EXISTS summary TEXT;
```

Or drop and recreate the table using the full migration in Section 8.

---

### Supabase PGRST116 — No rows returned

```
{'code': 'PGRST116', 'details': 'The result contains 0 rows', ...}
```

**Cause:** The GET query is filtering to 0 results (usually a misconfigured `.select()` call).

**Fix:** Ensure `standup_store.py` uses `.select("*")` without extra `.eq()` filters unless intentional.

---

### History feed not updating after save

**Cause:** JavaScript `loadHistory()` is not being called after the successful POST, or the POST itself is failing silently.

**Fix:**
1. Open browser DevTools → Network tab.
2. Submit the form and check: did `POST /api/standups` return 201?
3. Did `GET /api/standups` fire immediately after?
4. If POST returned a non-201 status, check the response body for the error message.

---

### Flask server starts but returns 500 on every POST

**Cause:** Most commonly the OpenAI or Supabase client failed to initialize (missing env vars).

**Fix:** Check the terminal where Flask is running. The full Python traceback is printed there. It will tell you exactly which service failed and why.

---

## 15. Contributing

### Reporting a bug

Open an issue with:
- What you expected to happen.
- What actually happened.
- The Flask server log output (terminal) for the failed request.
- The browser DevTools console output.

### Submitting a pull request

```bash
# Fork the repo, then:
git checkout -b feature/your-feature-name
# Make changes
git commit -m "feat: describe what you added"
git push origin feature/your-feature-name
# Open a PR against main
```

**Commit message conventions:**

| Prefix | Use for |
|---|---|
| `feat:` | New features |
| `fix:` | Bug fixes |
| `refactor:` | Code changes that don't add features or fix bugs |
| `docs:` | README and documentation only |
| `test:` | Adding or updating tests |

### Ideas for future improvement

- **Authentication** — Add Supabase Auth so each user sees only their own standups.
- **Team feed** — A shared view showing all team members' entries for the day.
- **Slack integration** — Post the formatted summary to a Slack channel automatically.
- **Date filtering** — Filter the history feed by date range.
- **Export** — Download standups as PDF or CSV.
- **Streak tracking** — Visualize how many consecutive days the user has submitted.

---

## License

MIT License — see [LICENSE](./LICENSE) for details.

---

*Built with Flask, OpenAI, and Supabase. Written to be read by humans first, machines second.*