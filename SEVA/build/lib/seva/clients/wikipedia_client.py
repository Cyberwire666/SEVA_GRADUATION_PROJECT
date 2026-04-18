import re

import requests
from bs4 import BeautifulSoup

from seva.models import Employee


class WikipediaClient:
    def search_key_people(self, company_name: str) -> list[Employee]:
        employees: list[Employee] = []
        page_title = company_name.strip().replace(" ", "_")
        url = f"https://en.wikipedia.org/wiki/{page_title}"
        print(f"[Wikipedia] Trying: {url}")

        try:
            response = requests.get(url, timeout=20)
            if not response.ok:
                print("[Wikipedia] Page not found or error.")
                return employees

            soup = BeautifulSoup(response.text, "html.parser")
            infobox = soup.find("table", class_="infobox")
            if not infobox:
                print("[Wikipedia] No infobox found.")
                return employees

            for row in infobox.find_all("tr"):
                header = row.find("th")
                if not header:
                    continue

                if "Key people" in header.get_text(strip=True):
                    cell = row.find("td")
                    if not cell:
                        continue

                    text = cell.get_text(" ", strip=True)
                    parts = re.split(r"[•,]", text)

                    for part in parts:
                        name = part.strip()
                        if not name:
                            continue

                        employees.append(
                            Employee(
                                name=name,
                                position="Key person",
                                link=url,
                                source="wikipedia",
                            )
                        )
                    break

            print(f"[Wikipedia] Parsed {len(employees)} key people.")
        except Exception as exc:
            print("[Wikipedia] Error:", exc)

        return employees