# AlterScore

AlterScore helps you practise everyday money decisions and see how your answers affect your score.

[Open the live app](https://alterscore.vercel.app/) · [Take the quick trial](https://alterscore.vercel.app/assessment?mode=trial) · [Read the API contract](docs/API_CONTRACTS.md)

<p align="center">
  <img src="docs/assets/readme/landing-desktop.png" alt="AlterScore landing page on desktop" width="960">
</p>

## What it does

The assessment is for students, first-time earners, and anyone who wants to practise without sharing identity or credit information. It combines calculations, judgement questions, and scenarios where each choice changes what happens next.

A fixed rubric sets how each answer contributes to the score. The production scorer runs in Python and uses no machine learning models, serialized model files, embeddings, or research artifacts.

## Two ways to try it

### Quick trial

Make five decisions in your browser and see an illustrative result right away. The trial result is unsigned.

### Full assessment

The full assessment gives you a Financial Decision Index from 0 to 100 and explains how it was calculated. FastAPI runs the assessment and signs the redacted public result with HMAC-SHA256. The verification link lets someone check the signature without access to the scoring logic.

<p align="center">
  <img src="docs/assets/readme/trial-results-desktop.png" alt="AlterScore quick trial result with score ring and explanation" width="960">
</p>

## Assessment lifecycle

When you start the full assessment, the server issues an anonymous form for one attempt. As you work through the branching scenarios, each decision affects the next step. On submission, the server checks the opaque response IDs, marks the attempt as used, and applies the rubric.

## Repository layout

| Area | Purpose |
| --- | --- |
| [`frontend/`](frontend/) | React 19 and Vite application for both assessment modes |
| [`backend/app/`](backend/app/) | FastAPI routes, v2 API contracts, and the scoring code |
| [`docs/`](docs/) | API, runtime, deployment, setup, and diagram documentation |
| [`scripts/ci/`](scripts/ci/) | Release packaging, smoke checks, and provenance validation |
| [`Dockerfile`](Dockerfile) | Docker image with only the files needed to run the backend |

## Run locally

Use Python 3.12 and Node.js `20.19.x` or `>=22.12.0`.

```bash
# Terminal 1: backend
python -m venv venv
# Windows: venv\Scripts\activate
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8000

# Terminal 2: frontend
cd frontend
npm install
npm run dev
```

Copy [`.env.example`](.env.example) to `.env`. Generate at least 32 random bytes, encode them as base64url, and use that value for `ALTERSCORE_SIGNING_SECRET`. If your API runs somewhere other than `http://127.0.0.1:8000/api`, set `VITE_API_BASE_URL` to its address.

## Validate changes

```bash
cd frontend
npm run lint
VITE_RELEASE_SHA=$(git rev-parse HEAD) npm run build
```

Production frontend builds need the full 40-character Git SHA. To check the deployed frontend and API together, run the smoke check in [Deployment](docs/DEPLOYMENT.md#post-deploy-smoke).

## Deploy

Vercel hosts the frontend, and a Hugging Face Docker Space runs FastAPI. The backend package leaves out local data, research directories, and model artifacts.

The workflow on `main` deploys the frontend. It publishes a new Hugging Face package when the backend files or signing-key version change, then records the commits running on both services. Set these values in the backend's hosting environment.

```text
ALTERSCORE_ENV=production
ALTERSCORE_API_VERSION=0.2.0
ALTERSCORE_RELEASE_SHA=<exact deployed commit>
ALTERSCORE_SIGNING_SECRET=<base64url secret with at least 32 random bytes>
ALTERSCORE_SIGNING_KEY_VERSION=<non-local key reference>
ALTERSCORE_CORS_ORIGINS=https://alterscore.vercel.app
```

For local settings, see [`docs/SETUP.md`](docs/SETUP.md). For deployment, smoke checks, and rollback, see [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Intended use

AlterScore is for financial education. It provides no financial advice, credit reports, credit offers, or predictions about repayment or creditworthiness. Keep its scores out of underwriting, eligibility, pricing, approval, denial, and other high-impact financial decisions.

## License

AlterScore uses the [MIT License](LICENSE).
