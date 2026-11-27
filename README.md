# PlacePrep - Placement Preparation Platform

A comprehensive platform to help candidates prepare for technical interviews at top companies. Features personalized prep programs, practice problems with in-browser code execution, mock exams, and progress tracking.

## Tech Stack

- **Frontend**: React 18 + TypeScript + Vite + Tailwind CSS
- **Backend**: Python FastAPI
- **Database**: Supabase (PostgreSQL + Auth + Realtime)
- **Code Editor**: Monaco Editor
- **Charts**: Chart.js + react-chartjs-2
- **State Management**: Zustand
- **AI**: OpenAI GPT-4o / Anthropic Claude

## Project Structure

```
PlacePrep/
├── frontend/                 # React + TypeScript + Vite
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/            # Page components
│   │   ├── hooks/            # Custom React hooks
│   │   ├── services/         # API clients (Supabase, Python backend)
│   │   ├── stores/           # Zustand state management
│   │   ├── types/            # TypeScript types
│   │   └── utils/            # Helpers
│   └── package.json
├── backend/                  # Python FastAPI
│   ├── app/
│   │   ├── api/              # API routes
│   │   ├── core/             # Config, security
│   │   ├── models/           # Pydantic models
│   │   ├── services/         # Business logic
│   │   ├── db/               # Database (Supabase client)
│   │   └── ai/               # AI integration
│   ├── requirements.txt
│   └── pyproject.toml
├── supabase/                 # Supabase migrations & config
│   └── migrations/
└── docker-compose.yml        # Local development
```

## Quick Start

### Prerequisites

- Node.js 18+
- Python 3.11+
- Docker (for Supabase local development)
- Supabase CLI (optional, for local development)

### Option 1: Docker Compose (Recommended)

```bash
# Clone and navigate
cd PlacePrep

# Copy environment files
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# Add your API keys to backend/.env
# OPENAI_API_KEY=your-key
# ANTHROPIC_API_KEY=your-key

# Start all services
docker-compose up -d

# Services will be available at:
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# Supabase Studio: http://localhost:54325
# Supabase API: http://localhost:54321
```

### Option 2: Manual Setup

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your keys

# Run migrations (requires Supabase running)
# See Supabase setup below

# Start server
uvicorn app.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Copy and configure environment
cp .env.example .env

# Start dev server
npm run dev
```

### Supabase Local Development

```bash
# Install Supabase CLI
npm install -g supabase

# Start Supabase
supabase start

# Apply migrations
supabase db reset

# Or use the migrations directly
# The migrations are in supabase/migrations/001_initial_schema.sql
```

## Environment Variables

### Backend (.env)

| Variable | Description | Required |
|----------|-------------|----------|
| `SUPABASE_URL` | Supabase project URL | Yes |
| `SUPABASE_ANON_KEY` | Supabase anon key | Yes |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key | Yes |
| `DATABASE_URL` | PostgreSQL connection string | Yes |
| `OPENAI_API_KEY` | OpenAI API key for AI features | No* |
| `ANTHROPIC_API_KEY` | Anthropic API key for AI features | No* |
| `SECRET_KEY` | JWT secret key | Yes |
| `ADMIN_USER_IDS` | JSON array of Supabase account UUIDs allowed to use `/api/admin` | No (default `[]`) |
| `CORS_ORIGINS` | Allowed CORS origins | Yes |

*At least one AI provider key is required for AI features.

### Frontend (.env)

| Variable | Description | Required |
|----------|-------------|----------|
| `VITE_SUPABASE_URL` | Supabase project URL | Yes |
| `VITE_SUPABASE_ANON_KEY` | Supabase anon key | Yes |
| `VITE_API_URL` | Backend API URL | Yes |

## Admin Workspace

A role-gated management dashboard at `/admin` for reviewing learners and provisioning accounts.

### Grant access

1. Sign up for a PlacePrep account. In **Supabase → Authentication → Users**, copy that account's **User UID**.
2. In `backend/.env`, set `ADMIN_USER_IDS` to a JSON array of authorized account IDs:

   ```dotenv
   ADMIN_USER_IDS=["00000000-0000-4000-8000-000000000001"]
   ```

3. Restart the backend, then refresh PlacePrep while signed in. Open **Admin** in the sidebar or go to `/admin`.

### What it does

- **Paginated user directory** — select a learner to see practice totals, mastery, streak, per-topic progress and their programs.
- **Create program** — generate a preparation program for any learner against a target company and role.
- **Add user** — provision a sign-in-ready account with an initial password.
- **Delete user** — permanently removes the account and its associated data; requires typing the learner's identity to confirm.

Authorization is enforced on every admin request by the backend allowlist, so a stale or patched UI cannot reach these endpoints. The default `[]` grants no access; remove a UID and restart the backend to revoke access. Administrator accounts cannot be deleted through this workspace. No database migration is required.

## Key Features

### 1. Personalized Prep Programs
- 8-week AI-generated preparation plans
- Based on target company, role, resume, and job description
- Weekly modules with learning objectives and curated questions

### 2. Practice Problems
- In-browser code editor (Monaco Editor)
- Support for Python, JavaScript, Java, C++
- Real-time code execution with Docker
- AI-powered code feedback and suggestions
- Test case validation

### 3. Mock Exams
- Timed exams calibrated to user's preparation level
- Question selection based on mastery (40% current, 40% stretch, 20% review)
- Auto-submit on time expiry
- Detailed results with topic breakdown

### 4. Progress Tracking
- Topic-wise mastery levels (Novice → Learning → Proficient → Expert)
- Weekly activity charts
- Weak area identification
- Personalized recommendations

### 5. AI Features
- Resume parsing and skill extraction
- Job description analysis
- Question generation for uncovered topics
- Code review and feedback
- Exam performance analysis

## API Endpoints

### Auth
- `POST /api/auth/register` - Register
- `POST /api/auth/login` - Login
- `POST /api/auth/logout` - Logout
- `GET /api/auth/me` - Get current user
- `PUT /api/auth/me` - Update profile

### Companies
- `GET /api/companies` - List companies
- `GET /api/companies/{id}` - Get company
- `GET /api/companies/{id}/roles` - Get company roles

### Questions
- `GET /api/questions` - List questions (filtered)
- `GET /api/questions/{id}` - Get question
- `GET /api/questions/{id}/solution` - Get solution
- `POST /api/questions/{id}/submit` - Submit solution

### Prep Programs
- `POST /api/prep/generate` - Generate personalized program
- `GET /api/prep/program` - Get current program
- `GET /api/prep/program/{id}/modules` - Get modules
- `GET /api/prep/modules/{id}` - Get module with questions
- `PUT /api/prep/modules/{id}/complete` - Complete module

### Practice
- `POST /api/practice` - Create practice session
- `GET /api/practice/sessions` - Get practice sessions
- `POST /api/practice/sessions/{id}/submit` - Submit solution

### Exams
- `POST /api/exams/generate` - Generate mock exam
- `GET /api/exams` - Get user exams
- `GET /api/exams/{id}` - Get exam
- `POST /api/exams/{id}/start` - Start exam
- `POST /api/exams/{id}/submit` - Submit answer
- `POST /api/exams/{id}/complete` - Complete exam
- `GET /api/exams/{id}/results` - Get results

### Progress
- `GET /api/progress` - Get progress summary
- `GET /api/progress/weak-areas` - Get weak areas
- `GET /api/progress/recommendations` - Get recommendations

### Admin (requires `ADMIN_USER_IDS`)
- `GET /api/admin/users` - List directory (paged)
- `POST /api/admin/users` - Create a user account
- `GET /api/admin/users/{id}` - Learner progress and programs
- `POST /api/admin/users/{id}/programs` - Generate a program for a learner
- `DELETE /api/admin/users/{id}` - Delete a non-admin user

## Deployment

Production runs on **Vercel** (frontend), **Render** (backend API) and **Supabase Cloud** (database/auth).
Both platforms watch this repository, so a push to `main` deploys automatically. `.github/workflows/ci.yml`
runs the backend tests and the frontend lint/build before each deploy.

### 1. Backend on Render (native Python)

1. Render → **New + → Web Service** → connect this repository.
2. Root Directory `backend`, Runtime **Python 3.11**, Plan **Free**.
3. Build Command `pip install -r requirements.txt`, Start Command
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, Health Check Path `/health`.
4. Set the environment variables (mirrored in `render.yaml`):

| Variable | Notes |
|----------|-------|
| `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | Supabase → Settings → API |
| `DATABASE_URL` | Required by config but unused — all data goes through Supabase REST |
| `ADMIN_USER_IDS` | JSON array of Supabase account UUIDs allowed to use `/api/admin` |
| `CORS_ORIGINS` | `["https://<your-app>.vercel.app"]`, set after step 2 |
| `DOCKER_ENABLED`, `LOCAL_CODE_EXECUTION_FALLBACK` | `false` — Render has no Docker daemon and the local fallback is unsandboxed |
| `GROQ_API_KEY`, `GEMINI_API_KEY` | Optional AI providers; features degrade gracefully when empty |
| `ENVIRONMENT` | `production` |

### 2. Frontend on Vercel

1. Vercel → **New Project** → import this repository.
2. Framework **Vite**, Root Directory `frontend`, Build Command `npm run build`, Output Directory `dist`.
3. Build-time environment variable: `VITE_API_URL=https://<your-app>.onrender.com`
   (the only Vite variable the app reads — see `frontend/.env.example`).
4. Deploy and copy the `.vercel.app` domain. `vercel.json` supplies the SPA fallback
   so deep links such as `/login` and `/admin` resolve.

### 3. Connect the two

1. Set `CORS_ORIGINS` on Render to the Vercel domain and let it redeploy.
2. Supabase → Authentication → URL Configuration: set the Site URL to the Vercel
   domain and add `https://<your-app>.vercel.app/reset-password` to the redirect URLs.

### Supabase (Supabase Cloud)
1. Create project at supabase.com
2. Run migrations in SQL editor
3. Get API keys from Settings > API
4. Update environment variables

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## License

MIT License - see LICENSE file for details.
