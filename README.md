# SIWES Recommender

A web-based internship recommendation system for Covenant University SIWES
placements. Final-year project, College of Science and Technology.

The system scores every active company against a student's profile using a
hybrid formula (text similarity, machine learning probability, industry fit,
location fit), ranks the matches, and explains why each one was picked.

For academic content (formula derivation, evaluation metrics, methodology,
defence answers) see `THESIS_NOTES.md`.

---

## What's in the box

- **Backend** (`app/`): FastAPI, SQLAlchemy, Pydantic, JWT auth, PostgreSQL.
- **Frontend** (`frontend/`): React, TypeScript, Vite, React Router.
- **ML** (`app/ml/`): scikit-learn Random Forest plus a Logistic Regression
  baseline, retrained from the database on demand.
- **Data** (`data/seed/`): the survey XLSX exports and reference CSVs
  (industries, skills, tools, cities, departments, department to industry map).

---

## First-time setup

You need Python 3.11 plus a local PostgreSQL with a database called
`siwes_recommendation_db`. Set the connection string and JWT secrets in `.env`
(template: `.env.example`).

Install Python dependencies:

```powershell
cd C:\Users\DELL\Desktop\backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Install frontend dependencies:

```powershell
cd frontend
npm install
```

Seed the database (taxonomy plus the company survey ingest):

```powershell
python -m app.scripts.seed_data
```

Load the historical placements (the student SIWES experience survey, used to
train the model):

```powershell
python -m app.scripts.build_dataset
```

Train the ML model:

```powershell
python -m app.scripts.train_recommendation_model
```

The model artefact is saved to the path in your `.env`
(`RECOMMENDATION_MODEL_PATH`). Run training again any time you've added new
historical placements.

---

## Running the app

Two PowerShell windows.

Backend:

```powershell
cd C:\Users\DELL\Desktop\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

Frontend:

```powershell
cd C:\Users\DELL\Desktop\backend\frontend
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`).

---

## Making a user an admin

Admin role is just a string in the `users.role` column. To promote a user you
already registered, run SQL directly against the database:

```sql
UPDATE users SET role = 'admin' WHERE email = 'your-email@example.com';
```

Sign out and sign back in for the new JWT to carry the admin role. The header
navbar will then show **Companies**, **Taxonomy**, and **Model** links.

What admins can do:

- **Companies** (`/admin/companies`): add new companies (name, industry, city, type, website, stipend), audit the full directory.
- **Taxonomy** (`/admin/taxonomy`): manage the master lists for industries,
  skills, and tools. New entries become available to every form immediately.
- **Model** (`/admin/ml`): view current model metrics (accuracy, precision,
  recall, F1, ROC AUC, cross-validated F1), see feature importances and the
  training class distribution, retrain the model, and upload new historical
  placements as CSV.

---

## Key endpoints

| Group | Path |
|---|---|
| Auth | `/auth/register`, `/auth/login`, `/auth/me` |
| Student profile | `/students/profile`, `/students/skills`, `/students/tools`, `/students/preferred-industries`, `/students/preferred-cities`, `/students/free-text-skills` |
| Recommendations | `/students/recommendations/generate`, `/students/recommendations/compare`, `/students/recommendations/history` |
| Bookmarks | `/students/bookmarks`, `/students/bookmarks/{company_id}` |
| Marketplace | `/marketplace/companies` |
| Reference data | `/reference/departments`, `/reference/industries`, `/reference/skills`, `/reference/tools`, `/reference/cities` |
| Dashboard | `/students/dashboard` |
| Admin companies | `/admin/companies/*` |
| Admin taxonomy | `/admin/taxonomy/*` |
| Admin reference | `/admin/reference/*` |
| Admin ML | `/admin/ml/metrics`, `/admin/ml/retrain` |
| Admin import | `/admin/historical-placements/import-csv` |

The full FastAPI docs live at `http://localhost:8000/docs` when the backend is
running.

---

## Troubleshooting

- **`401 Could not validate credentials`**: bearer token missing or expired,
  sign back in.
- **`404 Student profile not found`**: create the profile first via the
  Profile page or `POST /students/profile`.
- **`404 No candidate companies found`**: no active companies in the DB. 
  Re-run `python -m app.scripts.seed_data`.
- **`403 Admin access required`**: the JWT doesn't carry the admin role.
  Promote the user (see above) and sign back in.
- **`ml_model_used: false`** in a recommendation response: the model pickle
  is missing. Run `python -m app.scripts.train_recommendation_model`.
- **Frontend page blank, no error**: hard-refresh with `Ctrl+Shift+R`. Vite's
  HMR sometimes serves a stale bundle.
- **Backend reload loop after a code edit**: kill the uvicorn process and
  restart it. The reload watcher occasionally gets confused on Windows.

---

## Project layout

```
backend/
  app/
    config/        configuration loaders
    database/      SQLAlchemy session + Base
    main.py        FastAPI app, CORS, router registration
    ml/            saved model artefact, training metrics
    models/        SQLAlchemy ORM models
    routers/       FastAPI routers, grouped by feature
    schemas/       Pydantic request/response schemas
    scripts/       seed_data, build_dataset, train_recommendation_model
    services/      business logic, kept out of the routers
    utils/         JWT helpers, password hashing
  data/
    seed/          reference CSVs + survey XLSX
  frontend/
    src/
      components/  reusable UI primitives
      pages/       one file per route
      services/    api.ts client
      state/       AuthContext
      theme.ts     design tokens
  README.md
  THESIS_NOTES.md
  requirements.txt
```
