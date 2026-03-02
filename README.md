# Migration DSS (Frontend + Backend)

This project has:
- `migration_dss_backend_mongo` (FastAPI + MongoDB)
- `migration_dss_frontend` (React + Vite)

## 1) Prerequisites

- Python 3.10+ (backend)
- Node.js 18+ (frontend)
- MongoDB running locally on `mongodb://localhost:27017`

## 2) Run Backend

Open terminal 1:

```powershell
cd e:\GIF\DAM\migration_dss_backend_mongo #change your path

# create venv (skip if already created)
python -m venv .venv

# activate
.\.venv\Scripts\Activate.ps1

# install deps
pip install -r requirements.txt

# create .env from example
Copy-Item .env.example .env
```

### Important CORS note

Frontend runs on `http://localhost:5173` (Vite).  
Set `CORS_ORIGINS` in backend `.env` to include it, for example:

```env
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000
```

### Load datasets into MongoDB

```powershell
python -m app.services.dataset_loader --csv-dir datasets
```

### Start API

```powershell
uvicorn app.main:app --reload
```

Backend URLs:
- API: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`

## 3) Run Frontend

Open terminal 2:

```powershell
cd e:\GIF\DAM\migration_dss_frontend #change your path

# create .env from example
Copy-Item .env.example .env

# install deps
npm install

# start dev server
npm run dev
```

Frontend URL:
- `http://localhost:5173`

## 4) Quick Verify

1. Open backend docs: `http://127.0.0.1:8000/docs`
2. Check health endpoint: `GET /health`
3. Open frontend: `http://localhost:5173`
4. Create profile -> Run -> check results

## 5) Useful Commands

Frontend type-check:

```powershell
cd e:\GIF\DAM\migration_dss_frontend #change your path
npx tsc --noEmit
```

Backend syntax check:

```powershell
cd e:\GIF\DAM\migration_dss_backend_mongo #change your path
python -m py_compile app\main.py app\routers\profiles.py app\routers\runs.py app\services\engine.py
```

