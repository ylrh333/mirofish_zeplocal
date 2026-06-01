# Contributing to mirofish_zeplocal

Thanks for your interest in improving `mirofish_zeplocal`.

This repository is a maintained fork of `666ghj/MiroFish` focused on replacing Zep Cloud graph-memory features with a self-hosted local backend based on Neo4j and Qdrant.

## Development rules

- Keep upstream attribution and AGPL-3.0 license information intact.
- Do not commit real API keys, tokens, passwords, private seed documents, upload files, local databases, logs, or dependency directories.
- Use `.env.example` for placeholders only.
- Prefer small, reviewable pull requests.
- Update documentation when behavior or setup steps change.
- Add or update tests for graph backend, temporal memory, simulation, report, and deployment behavior when possible.

## Local setup

Prerequisites:

- Node.js 18+
- Python 3.11 or 3.12
- uv
- Docker, if you want to run Neo4j and Qdrant locally

Install dependencies:

```bash
npm run setup
cd backend
uv sync --python python3.12 --dev
```

Create local configuration:

```bash
cp .env.example .env
```

Then edit `.env` and fill in your own API keys. Do not paste real keys into issues, pull requests, logs, screenshots, or committed files.

## Run the app locally

Start infrastructure:

```bash
docker compose -f docker-compose.local.yml up -d
```

Start backend and frontend:

```bash
npm run dev
```

Default URLs:

- Frontend: http://localhost:3000
- Backend API: http://localhost:5001
- Neo4j browser: http://localhost:7474
- Qdrant API: http://localhost:6333

## Verification

Frontend build:

```bash
npm run setup
npm run build
```

Backend tests:

```bash
cd backend
uv sync --python python3.12 --dev
uv run pytest -q
```

Docker smoke check, when Docker files or deployment docs change:

```bash
docker compose up --build
```

## Pull request checklist

Before opening a pull request, check:

- [ ] The change has a clear user-facing reason.
- [ ] Relevant documentation is updated.
- [ ] Frontend build passes if frontend files changed.
- [ ] Backend tests pass if backend files changed.
- [ ] No secrets or local data are included.
- [ ] Generated artifacts such as `node_modules/`, `.venv/`, `frontend/dist/`, `backend/uploads/`, and local database files are not committed.

## Security and privacy

If you find a security issue, do not disclose secrets or private data in a public issue. Open a minimal issue describing the affected area, or contact the maintainer privately if you have a trusted channel.
