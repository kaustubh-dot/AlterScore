# Production rollback checklist

Rollback restores the frontend and backend commits recorded in a verified
release manifest.

## Preconditions

- Identify the non-expired release manifest. Use its `source_sha` as the
  workflow input and note its recorded `backend_release_sha`.
- Confirm the SHA is a previously reviewed release and the corresponding
  `ALTERSCORE_SIGNING_KEY_VERSION` is available.
- Confirm the Vercel and Hugging Face rollback credentials are configured and
  the provider's existing `/api/ready` signing check passes.
- Confirm the rollback reason and approver before starting the manual
  `rollback-release.yml` workflow.

## Automated paired rollback

Dispatch the manual workflow with the recorded SHA and confirmation:

```bash
gh workflow run rollback-release.yml \
  -f release_sha=<exact-40-character-reviewed-sha> \
  -f confirmation=ROLLBACK
```

The workflow shares one production-release queue with forward deployment,
first rejects a SHA without a non-expired post-smoke release-manifest artifact,
then confirms signing readiness and restores the recorded frontend. It
publishes the recorded backend if that release is absent from the running
Space, then runs the paired smoke check.
Deployment execution remains separately authorized and is not part of normal
release verification.

## Manual verification after restoration

1. Confirm the backend and frontend release metadata match their respective
   manifest SHAs and contract versions.
2. Confirm liveness and semantic readiness:

```bash
curl --fail https://<backend>/api/live
curl --fail https://<backend>/api/ready
python scripts/ci/smoke_release.py \
  --base-url https://<backend> \
  --frontend-url https://<frontend> \
  --expected-backend-sha <recorded-backend-sha> \
  --expected-frontend-sha <recorded-frontend-sha>
```

3. Confirm `/api/ready` reports `status=ready`, the frozen six checks in order,
   and six `pass` statuses.
4. Complete one HTTPS form/score/verification smoke test and confirm the
   verification response is redacted.
5. Confirm former scoring and analytics routes remain unavailable.
6. Record the rollback reason, selected SHA, signing-key reference, workflow
   run, and smoke result.

## Failure cases

| Symptom | Likely cause | Action |
| --- | --- | --- |
| `/api/live` fails | Process or image startup failure | Inspect serving logs and restore the last reviewed pair. |
| `/api/ready` is `503` or not ready | Missing signing configuration, invalid release SHA, or serving-store/instrument failure | Restore the exact runtime configuration and inspect all six checks. |
| Frontend reports different assessment versions | Contract, assessment, or scoring-policy versions differ | Restore a compatible frontend and API pair. |
| Verification is unavailable | Bounded in-memory state was lost or expired | Treat the result as unavailable and issue a fresh attempt. |
| Smoke replay check fails | Single-use attempt boundary changed | Stop traffic and restore the last reviewed pair. |

Historical research artifacts are not a rollback authority for public scoring.
In-memory attempts and verification records are not durable across restart or
rollback; open attempts may need to be restarted.
Do not commit, push, deploy, or execute rollback without separate authorization.
