# Traffic Violations DWH & Analytics System

A full-stack Data Warehouse (DWH) and analytics platform for managing, processing, and visualizing traffic violations. Built with **PostgreSQL**, **FastAPI**, and **Flutter**.

---

## Tech Stack

- **Database (DWH):** PostgreSQL 15 (star/relational schema, analytical SQL queries, seed & big-data generation)
- **Backend API:** Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, Pandas, `psycopg2`
- **Frontend:** Flutter (cross-platform: Android, iOS, Web, Windows, macOS, Linux)
- **Infrastructure:** Docker & Docker Compose, helper launch scripts (`start.py`, `run.ps1`, `run.bat`)

---

## Project Structure

```text
courseWork/
├── backend/                  # FastAPI REST API & data generation scripts
│   ├── app/                  # Application source (routers, models, services)
│   ├── .env.example          # Environment variables template
│   ├── Dockerfile            # Backend container image
│   ├── generate_bigdata.py   # Synthetic big-data generator
│   ├── init_db.py            # Database initialization script
│   └── requirements.txt      # Python dependencies
├── database/                 # SQL scripts for PostgreSQL DWH
│   ├── schema.sql            # DWH tables, constraints, and indexes
│   ├── seed_data.sql         # Initial reference/seed data
│   └── analytical_queries.sql# Analytical views & OLAP queries
├── flutter_app/              # Cross-platform Flutter client application
│   ├── lib/                  # Dart source code (screens, widgets, services)
│   └── pubspec.yaml          # Flutter dependencies
├── sample_data/              # Sample CSV/JSON datasets (KUpAP articles, violations)
├── docker-compose.yml        # Multi-container setup (PostgreSQL + FastAPI)
├── start.py / stop.py        # Cross-platform start/stop scripts
└── run.ps1 / run.bat         # Windows convenience launch scripts
```

---

## Quick Start

### Option 1: Docker Compose (Recommended)

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd courseWork
   ```

2. **Start PostgreSQL and FastAPI backend:**
   ```bash
   docker-compose up --build -d
   ```
   - PostgreSQL will be initialized automatically with `schema.sql`, `seed_data.sql`, and `analytical_queries.sql`.
   - Backend API will be available at `http://localhost:8000` (Swagger UI at `http://localhost:8000/docs`).

### Option 2: Manual Local Setup

#### 1. Backend
```bash
cd backend
cp .env.example .env
# Edit .env with your PostgreSQL credentials if needed

pip install -r requirements.txt
python init_db.py
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Flutter App
```bash
cd flutter_app
flutter pub get
flutter run
```

---

## Environment Variables

Copy `backend/.env.example` to `backend/.env` and configure:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `DB_HOST` | `localhost` | PostgreSQL host |
| `DB_PORT` | `5432` | PostgreSQL port |
| `DB_NAME` | `traffic_violations_dwh` | Database name |
| `DB_USER` | `postgres` | Database user |
| `DB_PASSWORD` | `postgres` | Database password |
| `SERVER_HOST` | `0.0.0.0` | FastAPI bind host |
| `SERVER_PORT` | `8000` | FastAPI bind port |
| `ENVIRONMENT` | `development` | Runtime environment |
