# AlterScore

AlterScore helps you practise everyday money decisions and see how your answers affect your score.

[Open the live app](https://alterscore.vercel.app/) · [Take the quick trial](https://alterscore.vercel.app/assessment?mode=trial)

The quick trial runs five decisions in your browser and shows an illustrative result. For the full assessment, FastAPI issues an anonymous, single-use form and applies a fixed scoring rubric. You get a Financial Decision Index from 0 to 100, an explanation, and a link to verify the signed result.

AlterScore is for financial education. Keep its scores out of lending, pricing, eligibility, and other high-impact financial decisions.

## Run locally

Use Python 3.12 and Node.js `20.19.x` or `>=22.12.0`. Run the backend from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
export ALTERSCORE_SIGNING_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m uvicorn backend.app.main:app --reload --port 8000
```

Run the frontend in a second terminal.

```bash
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). Vite proxies local API requests to port 8000. Set `VITE_API_BASE_URL` if you use a different API origin.

## Deployment

Vercel hosts the React frontend. FastAPI runs in a Hugging Face Docker Space. A push to `main` deploys the frontend and republishes the backend when its release inputs or signing-key version change.

The deployment workflow uses `VERCEL_TOKEN`, `VERCEL_PROJECT_ID`, `HF_TOKEN`, and `ALTERSCORE_SIGNING_KEY_VERSION` from GitHub Actions. `VERCEL_ORG_ID` is optional. Keep the signing secret in Hugging Face Space Secrets as `ALTERSCORE_SIGNING_SECRET`.

After the smoke check passes, the workflow stores a manifest with the deployed frontend and backend SHAs. To roll back, run [Roll back AlterScore release pair](.github/workflows/rollback-release.yml) with the source SHA from an unexpired manifest and the confirmation value `ROLLBACK`. A backend restart clears in-memory attempts and verification records.

The [readiness monitor](.github/workflows/keepalive.yml) requests `/api/ready` every 15 minutes and retries when the Space is starting. Keep GitHub Actions enabled if you rely on this schedule.

## License

AlterScore uses the [MIT License](LICENSE).
