from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = "HafizRP"
MAX_REPOS = 5
EXCLUDED_REPOS = {"hafizrp", "hafizrp.github.io"}
API_URL = f"https://api.github.com/users/{USERNAME}/repos?sort=pushed&per_page=100"
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
REPOS_PATTERN = re.compile(
    r"<!-- REPOS-START -->.*?<!-- REPOS-END -->", re.DOTALL
)


def fetch_repos() -> list[dict]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-readme-sync",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(API_URL, headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def clean_text(value: object) -> str:
    text = " ".join(str(value or "").split())
    return text.replace("|", "/")


def build_table(repos: list[dict]) -> str:
    rows = [
        "| Repository | Description | Primary Stack | Last Push |",
        "| :--- | :--- | :--- | :---: |",
    ]

    count = 0
    for repo in repos:
        name = repo.get("name", "")
        lower_name = name.lower()
        if (
            not name
            or lower_name in EXCLUDED_REPOS
            or lower_name.startswith("test")
            or repo.get("fork")
        ):
            continue

        url = repo.get("html_url") or f"https://github.com/{USERNAME}/{name}"
        description = clean_text(repo.get("description")) or "Personal project"
        homepage = repo.get("homepage") or ""
        if homepage.startswith(("http://", "https://")) and homepage not in description:
            description = f"{description} · [Live]({homepage})"

        language = clean_text(repo.get("language")) or "Code"
        stars = int(repo.get("stargazers_count") or 0)
        star_suffix = f" ⭐ {stars}" if stars > 0 else ""
        updated = clean_text(repo.get("pushed_at"))[:10] or "-"

        rows.append(
            f"| [**{clean_text(name)}**]({url}){star_suffix} "
            f"| {description} | `{language}` | `{updated}` |"
        )
        count += 1
        if count == MAX_REPOS:
            break

    if count == 0:
        rows.append("| — | No public repositories yet. | — | — |")

    return "\n".join(rows)


def main() -> None:
    repos = fetch_repos()
    table = build_table(repos)

    readme = README_PATH.read_text(encoding="utf-8")
    if not REPOS_PATTERN.search(readme):
        raise SystemExit("README.md is missing REPOS-START/REPOS-END markers.")

    replacement = f"<!-- REPOS-START -->\n{table}\n<!-- REPOS-END -->"
    updated_readme = REPOS_PATTERN.sub(lambda _: replacement, readme)
    README_PATH.write_text(updated_readme, encoding="utf-8")
    print(f"README.md synced with {table.count(chr(10)) - 1} repositories.")


if __name__ == "__main__":
    main()
