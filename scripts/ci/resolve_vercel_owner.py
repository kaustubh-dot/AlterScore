"""Resolve the configured Vercel project's owner for a noninteractive deployment."""

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def main():
    token = os.environ["VERCEL_TOKEN"]
    project_id = os.environ["VERCEL_PROJECT_ID"]
    if not re.fullmatch(r"prj_[A-Za-z0-9]+", project_id):
        raise ValueError("VERCEL_PROJECT_ID must be the project ID from Vercel settings")

    def get(path):
        request = Request(
            f"https://api.vercel.com{path}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        with urlopen(request, timeout=15) as response:
            return json.load(response)

    def project_owner(team_id=None):
        query = "?" + urlencode({"teamId": team_id}) if team_id else ""
        try:
            project = get(f"/v9/projects/{project_id}{query}")
        except HTTPError as error:
            if error.code in (403, 404):
                return None
            raise
        owner = project.get("accountId")
        if project.get("id") != project_id or not isinstance(owner, str):
            raise ValueError("Vercel project lookup did not return the configured project")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", owner):
            raise ValueError("Vercel returned an invalid project owner ID")
        return owner

    owner = project_owner()
    if owner is None:
        cursor = None
        while True:
            query = {"limit": 100}
            if cursor is not None:
                query["until"] = cursor
            result = get("/v2/teams?" + urlencode(query))
            for team in result.get("teams", []):
                if owner := project_owner(team["id"]):
                    break
            next_cursor = result.get("pagination", {}).get("next")
            if owner or next_cursor is None or next_cursor == cursor:
                break
            cursor = next_cursor
    if owner is None:
        raise ValueError("The Vercel token cannot access the configured project")
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as env_file:
        env_file.write(f"VERCEL_ORG_ID={owner}\n")
    print("Resolved owner for the configured Vercel project")


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        raise SystemExit(f"Vercel project lookup failed with HTTP {error.code}") from None
    except (ValueError, URLError) as error:
        raise SystemExit(str(error)) from None
