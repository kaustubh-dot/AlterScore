# Project structure

AlterScore is organized around a public deterministic v2 service and a Vercel
React frontend. Retired research payloads are excluded from the production
repository.

## Active layout

| Path | Role |
| --- | --- |
| `backend/app/api/v2/` | Anonymous form, score, verification, liveness, and readiness routes |
| `backend/app/instrument/` | Canonical server-owned objective and judgment instrument |
| `backend/app/branching/` | Deterministic financial-state transitions and replays |
| `backend/app/unified_scoring/` | Frozen score composition and explanation construction |
| `frontend/` | Assessment, quick trial, explainable results, and dashboard |
| `docs/` | API contract, architecture, setup, deployment, and rollback docs |

## Retired research boundary

The former ML source tree, serialized artifacts, explainers, training scripts,
client question bank, and admin surface are available in Git history.
The current release package contains only serving code and configuration.

## Deployment-critical files

| File | Role |
| --- | --- |
| `Dockerfile` | Allow-listed v2 serving image |
| `.dockerignore` | Build-context defense in depth |
| `backend/requirements.txt` | Human-reviewed direct serving dependencies |
| `backend/requirements.lock` | Hash-locked Linux production serving environment |
| `frontend/.env.production` | Public frontend API base URL |
| `.github/workflows/deploy-hf.yml` | Paired release from the current main commit with verified manifest retention |

The production entrypoint is `backend.app.main:app`. It does not load a model
manifest, serialized artifact, report, or legacy request logger.
