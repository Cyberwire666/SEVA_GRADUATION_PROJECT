import re

from seva.models import Employee


def parse_github_result(result: dict, company_name: str) -> Employee | None:
    link = result.get("link", "")
    title = result.get("title", "") or ""
    snippet = result.get("snippet", "") or ""

    if "github.com/" not in link:
        return None

    if any(bad in link for bad in ["/search?", "/topics/", "/orgs/"]):
        return None

    raw = title.replace("· GitHub", "").strip()
    match = re.search(r"\(([^)]+)\)", raw)
    name = match.group(1).strip() if match else raw
    position = snippet.strip()

    text = f"{title} {snippet}".lower()
    if company_name.lower() not in text:
        return None

    return Employee(
        name=name,
        position=position,
        link=link,
        source="github",
    )