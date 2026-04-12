# DormChef

DormChef is a recipe-sharing application for dorm kitchens. It lets users keep a lightweight kitchen inventory, add recipes, browse recipes, and search for dishes based on the ingredients they already have.

## Stack

- Frontend: React 19, TypeScript, Vite, pnpm
- Backend: FastAPI, SQLAlchemy, Alembic
- Database: PostgreSQL for runtime, SQLite for fast local test paths
- Delivery: Docker Compose with nginx serving the SPA and proxying `/api`

## Local development

### Frontend

```bash
cd frontend
pnpm install
pnpm run lint
pnpm run typecheck
pnpm run build
pnpm run dev
```

The frontend defaults to same-origin `/api`. To point it at a different backend during local development:

```bash
VITE_API_BASE_URL=http://localhost:8000/api pnpm run dev
```

### Backend

```bash
cd backend
pip install -e ".[dev]"
pre-commit install --hook-type pre-push
pytest tests --cov=app --cov-report=term-missing --cov-fail-under=70 -v
```

The repository includes a tracked `.pre-commit-config.yaml` with the spec's pre-push `flake8` and `bandit` gate. After installing the hook once, every `git push` runs the same checks locally before the remote CI starts.

The backend runtime expects a synchronous PostgreSQL URL such as:

```bash
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/dormchef
```

### Full stack

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
docker compose down -v
```

The stack publishes the frontend on `PUBLIC_PORT` and serves the backend behind nginx on `/api` without path rewrites.

## CI and deployment

The repository uses two GitHub Actions workflows:

- `CI`: backend checks, frontend checks, Docker Compose validation, and system smoke tests
- `Deploy`: runs after a successful `CI` workflow on `main`, syncs the tracked release tree to the remote host over SSH, writes the remote `.env`, and runs `docker compose up -d --build --remove-orphans`
- `Performance`: a manual Locust verification workflow for the `< 200 ms` P95 requirement from the original spec

Expected GitHub secrets for deployment:

- `SSH_HOST`
- `SSH_USER`
- `SSH_KEY`
- `SSH_DIR`
- `PUBLIC_PORT`

## Migrations

Schema changes are managed with Alembic:

```bash
cd backend
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/dormchef alembic upgrade head
```

The backend container runs `alembic upgrade head` before starting Uvicorn, so repeat deploys stay idempotent.

## Performance verification

The repository includes a Locust harness at `locustfile.py` and a manual `Performance` GitHub Actions workflow. Local verification uses the stack behind nginx so the measured path matches the shipped deployment shape:

```bash
cd backend
pip install -e ".[dev]"
cd ..
docker compose up -d --build
locust -f locustfile.py --headless -u 50 -r 5 -t 30s --host http://127.0.0.1:${PUBLIC_PORT:-8080}
docker compose down -v
```

## Authors

- [Nikita Timofeev](https://github.com/MoriSummerz)
- [Daniil Gazizullin](https://github.com/hikariatama)
- [Almaz Andukov](https://github.com/andiazdi)
- [Kirill Karsakov](https://github.com/Th1ef0)
