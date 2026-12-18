"""Reuse the running HF package when it matches the required backend inputs."""

import argparse
import json
import os
import re
import subprocess
from urllib.error import URLError
from urllib.request import urlopen


SHA = re.compile(r"[0-9a-f]{40}")
BACKEND_INPUTS = (
    "Dockerfile",
    ".dockerignore",
    "backend/app",
    "backend/requirements.txt",
    "backend/requirements.lock",
    "scripts/ci/prepare_hf_release.py",
)


def git(*args):
    return subprocess.run(
        ("git", *args), capture_output=True, text=True, timeout=30, check=False
    )


def read_json(url):
    with urlopen(url, timeout=15) as response:
        return json.load(response)


def deployed_package(base_url, space_repo, signing_key_version):
    """Require the running Space and its current immutable package to agree."""
    remote = git("ls-remote", "--exit-code", space_repo, "refs/heads/main")
    match = re.fullmatch(r"([0-9a-f]{40})\trefs/heads/main\n?", remote.stdout)
    if remote.returncode or match is None:
        return None
    package_commit = match[1]
    live = read_json(f"{base_url}/api/live")
    metadata = read_json(f"{space_repo}/raw/{package_commit}/release-metadata.json")
    if not isinstance(live, dict) or not isinstance(metadata, dict):
        return None
    backend_sha = live.get("release_sha")
    if (
        not isinstance(backend_sha, str)
        or SHA.fullmatch(backend_sha) is None
        or metadata.get("backend_release_sha") != backend_sha
        or metadata.get("signing_key_version") != signing_key_version
    ):
        return None
    return backend_sha, package_commit


def plan_backend(target_sha, base_url, space_repo, signing_key_version, *, exact):
    try:
        deployed = deployed_package(base_url, space_repo, signing_key_version)
        if deployed is not None:
            backend_sha, package_commit = deployed
            if backend_sha == target_sha:
                return backend_sha, package_commit
            if not exact and (
                git("merge-base", "--is-ancestor", backend_sha, target_sha).returncode == 0
                and git("diff", "--quiet", backend_sha, target_sha, "--", *BACKEND_INPUTS).returncode == 0
            ):
                return backend_sha, package_commit
    except (URLError, OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return target_sha, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-sha", required=True)
    parser.add_argument("--exact", action="store_true")
    args = parser.parse_args()
    if SHA.fullmatch(args.target_sha) is None:
        parser.error("--target-sha must be a lowercase Git SHA")
    backend_sha, package_commit = plan_backend(
        args.target_sha,
        os.environ["BACKEND_URL"],
        os.environ["HF_SPACE_REPO"],
        os.environ["SIGNING_KEY_VERSION"],
        exact=args.exact,
    )
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as output:
        output.write(f"BACKEND_RELEASE_SHA={backend_sha}\n")
        if package_commit is not None:
            output.write(f"BACKEND_PACKAGE_COMMIT={package_commit}\n")
        output.write(f"PUBLISH_BACKEND={'false' if package_commit else 'true'}\n")
    if package_commit:
        print(f"Reusing HF release {backend_sha}")
    else:
        print(f"Publishing HF release {backend_sha}")


if __name__ == "__main__":
    main()
