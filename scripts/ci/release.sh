#!/usr/bin/env bash
set -euo pipefail

scripts_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
package_dir="$RUNNER_TEMP/alterscore-hf-space"

vercel() {
  npx --yes vercel@69.5.0 "$@" --token "$VERCEL_TOKEN" --yes
}

case "$1" in
  preflight)
    python3 "$scripts_dir/smoke_release.py" --base-url "$BACKEND_URL" --preflight-signing
    ;;
  prepare-backend)
    test -n "$HF_TOKEN"
    backend_source="$PWD"
    if [ "$(git rev-parse HEAD)" != "$BACKEND_RELEASE_SHA" ]; then
      backend_source="$RUNNER_TEMP/backend-source"
      git worktree add --detach "$backend_source" "$BACKEND_RELEASE_SHA"
    fi
    python3 "$backend_source/scripts/ci/prepare_hf_release.py" \
      --source-root "$backend_source" --output "$package_dir" \
      --release-sha "$BACKEND_RELEASE_SHA" --signing-key-version "$SIGNING_KEY_VERSION"
    ;;
  stage-frontend)
    url="$(vercel deploy . --prod --skip-domain --build-env "VITE_RELEASE_SHA=$RELEASE_SHA")"
    case "$url" in
      https://*) ;;
      *) echo "Vercel did not return an HTTPS deployment URL" >&2; exit 1 ;;
    esac
    if [[ "$url" =~ [[:space:]] ]]; then
      echo "Vercel returned an invalid deployment URL" >&2
      exit 1
    fi
    printf 'DEPLOYED_FRONTEND_URL=%s\n' "$url" >> "$GITHUB_ENV"
    ;;
  publish-backend)
    cd "$package_dir"
    git init
    git config user.email "bot@alterscore.ai"
    git config user.name "AlterScore Deployment Bot"
    git add .
    git commit -m "deploy(hf): release ${BACKEND_RELEASE_SHA}"
    askpass="$(mktemp "$RUNNER_TEMP/hf-askpass.XXXXXX")"
    trap 'rm -f "$askpass"' EXIT
    cat > "$askpass" <<'ASKPASS'
#!/bin/sh
printf '%s\n' "$HF_TOKEN"
ASKPASS
    chmod 700 "$askpass"
    GIT_ASKPASS="$askpass" GIT_TERMINAL_PROMPT=0 \
      git -c credential.helper= -c credential.username=user \
      push "$HF_SPACE_REPO" HEAD:refs/heads/main --force
    printf 'BACKEND_PACKAGE_COMMIT=%s\n' "$(git rev-parse HEAD)" >> "$GITHUB_ENV"
    ;;
  promote-frontend)
    vercel promote "$DEPLOYED_FRONTEND_URL"
    ;;
  smoke)
    for attempt in $(seq 1 30); do
      if python3 "$scripts_dir/smoke_release.py" \
        --base-url "$BACKEND_URL" --frontend-url "$FRONTEND_URL" \
        --expected-backend-sha "$BACKEND_RELEASE_SHA" \
        --expected-frontend-sha "$RELEASE_SHA"; then
        exit 0
      fi
      if [ "$attempt" -lt 30 ]; then sleep 20; fi
    done
    echo "Production smoke checks did not pass for the recorded releases" >&2
    exit 1
    ;;
  *)
    echo "Unknown release step: $1" >&2
    exit 2
    ;;
esac
