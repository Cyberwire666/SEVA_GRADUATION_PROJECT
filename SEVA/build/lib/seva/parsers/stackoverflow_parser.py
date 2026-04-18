from seva.models import Employee


def parse_stackoverflow_result(result: dict, company_name: str) -> Employee | None:
    link = result.get("link", "")
    title = result.get("title", "") or ""
    snippet = result.get("snippet", "") or ""

    if "stackoverflow.com/users" not in link:
        return None

    raw = title.replace(" - Stack Overflow", "").strip()
    name = raw
    position = snippet.strip()

    text = f"{title} {snippet}".lower()
    if company_name.lower() not in text:
        return None

    return Employee(
        name=name,
        position=position,
        link=link,
        source="stackoverflow",
    )