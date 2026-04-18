from seva.models import Employee


def is_probably_person(employee: Employee) -> bool:
    name = employee.name.strip()
    link = employee.link

    if not name or len(name.split()) < 2:
        return False

    if "linkedin.com/in/" in link:
        return True
    if "github.com/" in link:
        return True
    if "twitter.com/" in link or "x.com/" in link:
        return True
    if "stackoverflow.com/users" in link:
        return True
    if employee.source == "wikipedia":
        return True

    return False