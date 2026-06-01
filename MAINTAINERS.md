# Maintainers

This repository is maintained as a self-hosted local graph backend edition of `666ghj/MiroFish`.

## Current maintainer

- GitHub: `ylrh333`
- Repository: https://github.com/ylrh333/mirofish_zeplocal

## Maintenance scope

The maintainer is responsible for this fork's local-backend changes, including:

- keeping upstream attribution and AGPL-3.0 license terms intact;
- maintaining the `GRAPH_BACKEND=local` path based on Neo4j and Qdrant;
- keeping the optional `GRAPH_BACKEND=zep` path understandable for users who still need it;
- documenting local source and Docker deployment;
- reviewing changes that affect graph storage, entity extraction, temporal memory, simulations, reports, and deployment;
- avoiding committed secrets, local databases, uploaded documents, logs, and generated dependency artifacts.

## Upstream relationship

This is not the upstream MiroFish repository. It is a maintained fork focused on local self-hosting and Zep Cloud replacement. Changes that are broadly useful should be considered for upstream contribution when they are stable and compatible with the upstream project direction.

## Verification commands

Before publishing significant changes, run the relevant checks:

```bash
npm run setup
npm run build

cd backend
uv sync --python python3.12 --dev
uv run pytest -q
```

If Docker behavior changes, also verify:

```bash
docker compose up --build
```

Do not publish Docker images or add/modify CI/CD workflows without an explicit maintainer decision.
