# AutoStack Library (Next.js + FastAPI)

## Structure

    backend/app/
      api/            HTTP routes and permission checks
      services/       business workflows and database transactions
      repositories/   database queries
      domain/         pure rules: fines, IDs, analytics
      models/         ORM tables
      schemas/        request and response validation
      core/           config, database, security, errors
    frontend/src/
      app/            pages (one folder per URL)
      features/       screens grouped by topic
      components/     reusable UI and layout
      hooks/  lib/  types/

## Setup

Needs Python 3.10+, Node.js 20.9+ and MySQL 8.

### 1. Database
- **Existing database:** back it up, then run `backend/sql/upgrade_existing.sql`.
  Check `DESCRIBE student;` for a `Division` column (see the note in that file).
- **New database:** run `backend/sql/schema.sql`.

### 2. Backend

    cd backend
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
    pip install -r requirements-dev.txt
    cp .env.example .env             # Windows: copy .env.example .env
    # edit .env: database password, SECRET_KEY, ADMIN_PASSWORD
    uvicorn app.main:app --reload --port 8000

API docs: http://127.0.0.1:8000/docs

### 3. Frontend (second terminal)

    cd frontend
    npm install
    npm run dev

Open http://localhost:3000. If the API is elsewhere, set `API_URL` in `frontend/.env.local`.

## Checks

    cd backend  && pytest && ruff check . && ruff format --check .
    cd frontend && npm run lint && npm run typecheck && npm run build

## Coding standards
- Routes stay thin. Rules go in `services/` or `domain/`, queries in `repositories/`.
- Only `frontend/src/lib/api.ts` calls the backend.
- Reuse `components/ui` before writing new markup.
- Keep `frontend/src/types/library.ts` in step with `backend/app/schemas`.

## Upgrade to version 3
1. Back up the database.
2. New database: run `backend/sql/schema.sql` first. Existing database: run `upgrade_existing.sql` first
   if you have not already.
3. Run `backend/sql/upgrade_v3.sql` **once**.
4. `pip install -r requirements-dev.txt` (adds `python-multipart`, `segno`).
5. In `backend/.env`, replace `SESSION_HOURS` with `SESSION_DAYS=14` and add the SMTP and payment
   settings from `.env.example`.
6. Delete `frontend/.next` and restart both servers.
7. In User Directory, use **Set Password** for each existing student before they can sign in.

Back up `backend/uploads/` (librarian photos and PDFs) together with the database.

## Newest-first ordering upgrade (existing installations)
Before deploying the newest-first backend, select the existing database and run
`backend/sql/upgrade_record_created_at.sql` once. On a new installation,
`schema.sql` already includes these columns; do not run this upgrade there.
The script adds immutable creation timestamps for books, members, librarians
and loans. Existing records keep NULL because their real creation time is unknown.
They appear after timestamped records, with a deterministic ID fallback (loans
also use their old issue date). Updates do not reset creation time. Other
chronological lists use their auto-increment IDs. Contest scores and analytics
rankings keep their original ranking rules. Dates in the UI and reminder
messages use DD/MM/YYYY; database and API date values stay ISO-compatible.

## Behaviour
- Login is limited to 5 attempts a minute for each account (counted per server process).
- Loans last 7 days. Warning mails go out 1 day before and on the due date, then ₹5 per day applies.
  They need SMTP settings and the backend running. Manual run: `python -m app.services.reminders`.
- Returns are done with the **Return** button in Transaction Records.
- Online fine payments are verified by the librarian; UPI/bank transfers give the app no confirmation.
- Logins last 14 days for all roles.
- Students and staff are "users". The database table is still named `student`.
- One book at a time per user (unchanged).
- Admin login comes from `.env`; passwords are stored hashed.
