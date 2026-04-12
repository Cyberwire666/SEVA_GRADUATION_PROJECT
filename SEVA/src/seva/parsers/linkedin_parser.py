from seva.models import Employee


def parse_linkedin_result(result: dict, company_name: str) -> Employee | None:
    link = result.get("link", "")
    title = result.get("title", "") or ""
    snippet = result.get("snippet", "") or ""

    if "linkedin.com/in/" not in link:
        return None

    bad_parts = ["/jobs/", "/learning/", "/company/", "/school/"]
    if any(bad in link for bad in bad_parts):
        return None

    raw = title.replace("| LinkedIn", "").strip()
    name = raw
    position = snippet.strip()

    if "-" in raw:
        parts = raw.split("-", maxsplit=1)
        name = parts[0].strip()
        position = parts[1].strip() or snippet.strip()

    text = f"{title} {snippet}".lower()
    if company_name.lower() not in text:
        return None

    return Employee(
        name=name,
        position=position,
        link=link,
        source="linkedin",
    )