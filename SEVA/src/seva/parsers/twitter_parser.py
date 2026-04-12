from seva.models import Employee


def parse_twitter_result(result: dict, company_name: str) -> Employee | None:
    link = result.get("link", "")
    title = result.get("title", "") or ""
    snippet = result.get("snippet", "") or ""

    if "twitter.com/" not in link and "x.com/" not in link:
        return None

    bad_parts = ["/status/", "/search?", "/i/", "/home", "/explore"]
    if any(bad in link for bad in bad_parts):
        return None

    raw = title.replace("| X", "").replace("| Twitter", "").strip()
    name = raw

    if "(@" in raw and ")" in raw:
        name = raw.split("(@", 1)[0].strip()

    position = snippet.strip()

    text = f"{title} {snippet}".lower()
    if company_name.lower() not in text:
        return None

    return Employee(
        name=name,
        position=position,
        link=link,
        source="twitter",
    )