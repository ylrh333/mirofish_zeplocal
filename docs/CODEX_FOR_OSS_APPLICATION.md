# OpenAI Codex for OSS maintainer application notes

This repository is a maintained fork of `666ghj/MiroFish` focused on making the project easier to self-host without depending on Zep Cloud for graph memory.

## Maintenance scope

- Replace Zep Cloud graph-memory paths with a local graph backend.
- Keep upstream MiroFish behavior available through `GRAPH_BACKEND=zep` when needed.
- Provide a default self-hosted backend using Neo4j for graph storage and Qdrant for vector retrieval.
- Document local deployment, Docker deployment, and verification steps for new maintainers.
- Add regression tests around the temporal graph-memory layer.

## Why this matters for OSS users

The upstream project demonstrates a useful multi-agent simulation workflow, but its default graph-memory path depends on a hosted service. This fork reduces that adoption barrier by making the graph layer self-hostable:

- lower external service dependency;
- better privacy for local simulations and private seed documents;
- easier experimentation in classrooms, local labs, and small teams;
- a clearer migration path between cloud graph memory and local graph memory.

## Current evidence of maintenance

- Public AGPL-3.0 repository: https://github.com/ylrh333/mirofish_zeplocal
- Documented upstream attribution in `README.md` and `README-ZH.md`.
- Local deployment guide in `docs/DEPLOYMENT.md`.
- Zep replacement checklist in `docs/ZEP_REPLACEMENT_CHECKLIST.md`.
- Backend tests in `backend/tests/`.
- Verified locally:
  - `npm run setup && npm run build`
  - `cd backend && uv sync --python /opt/homebrew/bin/python3.12 --dev && uv run pytest -q`

## Suggested short application answer

I maintain `mirofish_zeplocal`, an AGPL-3.0 fork of `666ghj/MiroFish` that replaces the default Zep Cloud graph-memory dependency with a self-hosted local graph backend using Neo4j, Qdrant, and OpenAI-compatible LLM APIs. The goal is to make MiroFish easier to run privately and cheaply for OSS users who want local multi-agent simulation without depending on a hosted graph-memory service.

My maintenance work includes backend abstraction for graph storage, local entity/relationship storage, temporal memory handling, documentation for self-hosted deployment, and regression tests for the temporal graph-memory layer. I plan to use Codex to keep this fork compatible with upstream MiroFish, review graph-backend changes, expand tests, improve setup automation, and convert the Zep replacement checklist into continuously verified tasks.

## Suggested longer application answer

`mirofish_zeplocal` is my maintained fork of `666ghj/MiroFish`, a multi-agent simulation and prediction engine. My fork focuses on an OSS adoption problem: the original graph-memory workflow depends on Zep Cloud, which can be a barrier for users who want to self-host, reduce cost, or keep simulation seed documents private.

I am maintaining a local graph-memory edition that uses Neo4j for graph storage, Qdrant for vector retrieval, and OpenAI-compatible LLM APIs for extraction and summarization. The repository keeps upstream attribution and the AGPL-3.0 license, documents local and Docker deployment, and includes a Zep replacement checklist plus backend tests around temporal memory behavior.

Codex would directly help me maintain this project by accelerating upstream compatibility checks, graph-backend refactors, test generation, documentation updates, and reproducible setup verification. My next maintenance goals are to add CI, improve Docker health checks, expand local graph integration tests, and keep the fork easy for other OSS users to run and contribute to.

## Repository improvements that would strengthen the application

High priority:

1. Add GitHub repository description and topics.
   - Description: `Self-hosted local graph backend edition of MiroFish using Neo4j, Qdrant, and OpenAI-compatible LLM APIs.`
   - Topics: `multi-agent`, `simulation`, `graph-rag`, `neo4j`, `qdrant`, `llm`, `self-hosted`, `zep`, `openai`, `oss`.

2. Add a concise `MAINTAINERS.md` explaining who maintains this fork and what maintenance responsibilities are covered.

3. Add `CONTRIBUTING.md` with local setup, test commands, issue/PR expectations, and security note about not submitting secrets.

4. Add a small CI workflow after confirmation, because modifying CI/CD configuration is a red-line action under the local project rules.
   - Frontend: `npm run setup && npm run build`.
   - Backend: use Python 3.12, `cd backend && uv sync --dev && uv run pytest -q`.

5. Turn `docs/ZEP_REPLACEMENT_CHECKLIST.md` from mostly pending checkboxes into a verified roadmap: mark tested items, link tests, and open issues for remaining work.

Medium priority:

6. Add architecture documentation for the graph backend abstraction.
7. Add release notes / changelog for `0.1.0`.
8. Add issue templates for bug reports and local deployment problems.
9. Add health checks to Docker Compose for Neo4j, Qdrant, backend, and frontend.
10. Add a minimal demo seed file and a smoke-test script that verifies setup without real private data.
