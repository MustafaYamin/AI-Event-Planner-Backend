# AI Event Planner - Backend

This is the FastAPI backend for the AI Event Planner application. It serves as the bridge between the Next.js frontend, Supabase database, and Google Gemini for agentic event planning.

## Tech Stack
- **Framework:** FastAPI
- **Database:** Supabase (PostgreSQL)
- **AI Agent:** Google Gemini (gemini-2.5-flash) via `google-genai` SDK
- **External Integrations:** Google Calendar API, SMTP Email
- **Authentication:** Custom JWT authentication using PyJWT and bcrypt

## Project Structure
The backend is structured into domain-specific modules:

```
AI-Event-Planner-Backend/
├── app/
│   ├── main.py             # Application entry point and API routes
│   ├── db/
│   │   └── database.py     # Supabase client and DB queries
│   ├── models/
│   │   └── schemas.py      # Pydantic models for request/response validation
│   └── services/
│       ├── agent.py        # Gemini Agent logic and system prompt
│       └── tools.py        # Tools the agent can call (Calendar, Email, Search)
├── scripts/
│   ├── get_google_token.py # Generate Google OAuth token
│   ├── run_migration.py    # Trigger DB migrations/triggers on Supabase
│   ├── verify_calendar.py  # Test script for Google Calendar integration
│   ├── verify_email.py     # Test script for SMTP email
│   ├── verify_setup.py     # End-to-end setup verification
│   └── sql/                # SQL definitions for the Supabase tables
├── requirements.txt        # Python dependencies
└── README.md
```

## Setup Instructions

### 1. Environment Variables
Copy `.env.example` to `.env` and fill in the following variables:

```env
GEMINI_API_KEY=your_gemini_api_key

SUPABASE_URL=your_supabase_project_url
SUPABASE_KEY=your_supabase_service_role_key

NEXT_PUBLIC_SUPABASE_URL=your_supabase_project_url
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=your_supabase_anon_key

SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_specific_password

JWT_SECRET=your_super_secret_jwt_key
```

### 2. Install Dependencies
```bash
python -m venv venv
# Activate the venv, then:
pip install -r requirements.txt
```

### 3. Database Setup (Supabase)
In your Supabase SQL editor, you must manually run the SQL commands to create the `users`, `events`, `conversations`, and `conversation_messages` tables. The exact schemas were provided during setup.

### 4. Running the Server locally
To start the FastAPI server with hot-reloading:

```bash
uvicorn app.main:app --reload
```
The server will run on `http://localhost:8000`.

### 5. API Documentation
Once the server is running, navigate to `http://localhost:8000/docs` to see the automatically generated Swagger UI documentation for all endpoints.

## Scripts

Several utility scripts are available in the `scripts/` folder:
- **`verify_setup.py`**: Runs a quick test against your environment variables to ensure API keys are valid.
- **`get_google_token.py`**: A helper script to authenticate with Google and retrieve `token.json` for calendar access.
- **`verify_calendar.py`** & **`verify_email.py`**: Test the individual agent tools in isolation before running the full server.
