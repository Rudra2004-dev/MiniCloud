# MiniCloud

**A self-hosted cloud application deployment platform.**

MiniCloud is a developer-focused platform designed to simplify application deployment using containerization and infrastructure automation.

## Tech Stack

- **Backend:** Python, FastAPI
- **Database:** PostgreSQL
- **ORM:** SQLAlchemy 2
- **Migrations:** Alembic
- **Infrastructure:** Docker, Docker Compose
- **Testing:** Pytest
- **Code Quality:** Ruff
- **Dependency Management:** uv
- **CI/CD:** GitHub Actions

## Architecture

MiniCloud is designed around two major components:

- **Control Plane:** Manages users, projects, deployments and infrastructure configuration.
- **Execution Plane:** Handles application builds, containers, networking and runtime management.

## Local Development

### Prerequisites

- Python 3.12+
- uv
- Docker Desktop
- Git

### Setup

Clone the repository and enter the project directory.

Install dependencies:

```bash
uv sync
```

Create your environment file:

```bash
cp .env.example .env
```

Start PostgreSQL:

```bash
docker compose up -d
```

Start the API:

```bash
uv run uvicorn app.main:app --reload
```

API documentation:

http://127.0.0.1:8000/docs

### Run Tests

```bash
uv run pytest -v
```

### Run Linting

```bash
uv run ruff check .
```

## Project Status

Phase 1: Project initialization and infrastructure foundation.

More features will be introduced incrementally as MiniCloud evolves into a self-hosted deployment platform.

## License

MIT