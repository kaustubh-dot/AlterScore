# Deployment

AlterScore releases the public FastAPI v2 service and React SPA as one
coherent release. Pushes to `main` trigger deployments. The rollback workflow
runs on manual request.

## Release identity

Every release records separate 40-character Git SHAs for the frontend and the running backend:

```text
contract_version=2.0
assessment_version=india-en-3.0.0
scoring_policy_version=readiness-rubric-1.1.0
source_sha=<exact reviewed commit>
frontend_release_sha=<same exact reviewed commit>
backend_release_sha=<commit running on Hugging Face>
```

Vercel uses the reviewed SHA to identify the production build. The browser
checks the contract, assessment, and scoring-policy versions on form and
score responses. The commit SHA identifies the deployed code for smoke tests
and rollback.

The backend image receives `ALTERSCORE_RELEASE_SHA` through the Docker build
argument. Production readiness also requires a non-local
`ALTERSCORE_SIGNING_KEY_VERSION` and a valid `ALTERSCORE_SIGNING_SECRET`.
The signing secret is never stored in source, the frontend, image layers, or
the generated package. The generated Hugging Face package contains a
secret-free `release-metadata.json` with the release and key-version reference.

Required backend runtime values:

```text
ALTERSCORE_ENV=production
ALTERSCORE_API_VERSION=0.2.0
ALTERSCORE_RELEASE_SHA=<exact deployed commit>
ALTERSCORE_SIGNING_SECRET=<base64url secret with at least 32 random bytes>
ALTERSCORE_SIGNING_KEY_VERSION=<non-local key reference>
ALTERSCORE_CORS_ORIGINS=https://alterscore.vercel.app
```

## Deployment workflow

`deploy-hf.yml` runs on pushes to `main`. It rejects runs whose SHA is no
longer the `main` tip, serializes with rollback in one production-release
queue, checks out that exact SHA, and requires the Vercel
signing-key-version and frontend credentials. A backend publication also
requires the Hugging Face write token.

Vercel builds and stages production from the reviewed commit using its SHA as
`VITE_RELEASE_SHA`. A failed frontend build stops the release before the
Hugging Face package is published. Before packaging, the workflow checks the
running backend SHA against the immutable HF revision and compares the
serving files, Docker inputs, package builder, and signing-key reference.
When they match the release inputs, it keeps the live HF revision. Otherwise,
it publishes a new package before promoting the staged frontend. The smoke
check verifies both expected SHAs at the production URLs. Git-based Vercel deployments are
disabled for this project.

The Vercel CLI is version-pinned in both forward deployment and rollback so a
mutable `latest` package is not executed with production credentials.

Configure the signing secret in Hugging Face Space Secrets. Publication
requires the running backend's signing readiness check to pass. The post-deploy smoke gate
verifies readiness and the scoring contract before recording the release. The package itself binds the
non-secret signing-key version and never contains the signing secret.

## Runtime probes

- `/api/live` is the process liveness and release-metadata probe.
- `/api/ready` is the public v2 readiness contract.

The Docker healthcheck and scheduled monitor call `/api/ready` and require
HTTP success, `status=ready`, the frozen six check names in order, and every
check to report `pass`. A degraded or not-ready scorer cannot appear healthy.
Readiness does not inspect model files or retired research.

## Post-deploy smoke

The deployment workflow runs the standard-library smoke runner after the
backend package is published and the frontend target is available:

```bash
python scripts/ci/smoke_release.py \
  --base-url https://coolbot22-alterscore-backend.hf.space \
  --frontend-url https://alterscore.vercel.app \
  --expected-backend-sha <running-backend-sha> \
  --expected-frontend-sha <deployed-frontend-sha>
```

It checks live/readiness metadata, readiness semantics, the frozen 18-plus-6
form shape, wrong-version rejection, a valid score, redacted verification,
single-use replay rejection, and the exact release/version fragments in the
frontend bundle. Response bodies, tokens, submissions, and secrets are never
printed.

After a successful paired smoke, the workflow uploads a concrete secret-free
release-manifest artifact derived from
`docs/RELEASE_MANIFEST_TEMPLATE.json`. Record its workflow URL with the
release. Rollback first validates the current `main` control plane, resolves
the exact active `deploy-hf.yml` workflow ID, selects a completed successful
same-repository run for the requested `main` SHA, and queries artifacts only
inside that run. It requires exactly one non-expired, size-bounded
`release-manifest-<SHA>` artifact and binds the manifest's workflow URL to that
exact run before checkout. A same-name artifact from another workflow or run
cannot authorize restoration. The filtered workflow-run search retrieves and
validates up to ten 100-run pages, matching GitHub's documented 1,000-result
search cap. Missing pages, duplicate IDs, or totals that change during
pagination fail closed; a valid run on a later page remains selectable.

## Rollback

`rollback-release.yml` is manual only. It requires the exact SHA from a
non-expired verified release-manifest artifact, explicit `ROLLBACK`
confirmation, HF credentials, Vercel credentials, signing-key version, and
the bound canonical frontend URL. The validation code executes from the
current protected `main` control-plane commit rather than the target release.
It validates the manifest, target URLs, smoke status, workflow provenance,
package commit, and Git ancestry before checkout. It restores the frontend
from its recorded SHA and publishes the backend from its recorded SHA when
the matching package is not already live. It then smoke-tests the pair. Use it only after
recording the release manifest and rollback reason.

Attempts and verification records are bounded in memory. A restart or rollback
can invalidate in-flight attempt tokens and make prior verification links
unavailable; issue a fresh form after the pair is healthy.

Do not place signing material in repository variables, frontend variables,
image layers, logs, URLs, or release metadata. Commit, push, deploy, and
rollback execution require separate authorization from this implementation.
