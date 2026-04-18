import csv
import re
from pathlib import Path

from seva.config import settings
from seva.models import Employee
from seva.utils import slugify


def build_email_guesses(name: str, domain: str) -> tuple[str, str]:
    if not domain or not name:
        return "", ""

    parts = name.split()
    if len(parts) < 2:
        return "", ""

    first = re.sub(r"[^a-z]", "", parts[0].lower())
    last = re.sub(r"[^a-z]", "", parts[-1].lower())

    return (
        f"{first}.{last}@{domain}",
        f"{first}{last}@{domain}",
    )


def save_employees_to_csv(
    company_name: str,
    employees: list[Employee],
    domain: str = "",
) -> Path:
    output_dir = Path(settings.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = output_dir / f"employees_{slugify(company_name)}.csv"

    fieldnames = [
        "name",
        "position",
        "link",
        "source",
        "domain",
        "email_guess_1",
        "email_guess_2",
    ]

    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for employee in employees:
            email1, email2 = build_email_guesses(employee.name, domain)
            writer.writerow(
                {
                    "name": employee.name,
                    "position": employee.position,
                    "link": employee.link,
                    "source": employee.source,
                    "domain": domain or "",
                    "email_guess_1": email1,
                    "email_guess_2": email2,
                }
            )

    print(f"\n[CSV] Domain OSINT results saved to: {filename}\n")
    return filename