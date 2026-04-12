from pathlib import Path
import time

import pandas as pd

from seva.clients import LinkedInClient, TwitterClient
from seva.config import settings
from seva.exporters.tweet_csv import save_tweets_to_csv
from seva.utils import slugify


class KeywordService:
    def __init__(self) -> None:
        self.linkedin = LinkedInClient()
        self.twitter = TwitterClient()

    def scrape_linkedin_by_keywords(
        self,
        company_name: str,
        search_term: str,
        location: str = "",
        max_results: int = 50,
    ):
        print("\n[=] LinkedIn keyword scraping via staffspy ...\n")

        staff = self.linkedin.scrape_staff(
            company_name=company_name,
            search_term=search_term,
            location=location,
            max_results=max_results,
        )

        filename = (
            f"{slugify(company_name)}_{slugify(search_term)}_linkedin_staff.csv"
        )
        file_path = Path(settings.output_dir) / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)

        staff.to_csv(file_path, index=False, encoding="utf-8")
        print(staff)
        print(f"\n[CSV] LinkedIn keyword results exported to {file_path}\n")
        return staff, file_path

    def scrape_x_tweets(
        self,
        company_name: str,
        search_term: str,
        query: str,
        limit: int,
    ):
        tweets = self.twitter.scrape_tweets(query, limit=limit)
        filename = f"{slugify(company_name)}_{slugify(search_term)}_x_tweets.csv"
        file_path = save_tweets_to_csv(tweets, filename)
        return tweets, file_path

    @staticmethod
    def _extract_search_name(full_name: str) -> str:
        parts = str(full_name).strip().split()
        return " ".join(parts[:2])

    @staticmethod
    def _extract_company_from_domain(domain: str, fallback: str = "company") -> str:
        if not domain:
            return fallback
        return str(domain).strip().split(".")[0]

    def enrich_employees_from_csv(
        self,
        input_file: str,
        output_file: str | None = None,
        session_sleep_seconds: int = 2,
    ):
        input_path = Path(input_file)
        if not input_path.exists():
            raise FileNotFoundError(f"Input CSV not found: {input_file}")

        df_input = pd.read_csv(input_path)
        print(f"Loaded {len(df_input)} entries to search.")

        all_results = []

        for index, row in df_input.iterrows():
            original_name = str(row.get("name", "")).strip()
            search_name = self._extract_search_name(original_name)

            domain = str(row.get("domain", "")).strip()
            company = self._extract_company_from_domain(domain, fallback="company")

            print(
                f"[{index + 1}/{len(df_input)}] "
                f"Searching for: {search_name} at {company}..."
            )

            try:
                staff = self.linkedin.scrape_staff(
                    company_name=company,
                    search_term=search_name,
                    location="",
                    max_results=1,
                )

                if not staff.empty:
                    search_term_value = f"{company} - {search_name}"

                    if "search_term" not in staff.columns:
                        staff.insert(0, "search_term", search_term_value)
                    else:
                        staff["search_term"] = search_term_value

                    staff["original_name"] = row.get("name", "")
                    staff["original_email_guess"] = row.get("email_guess_1", "")
                    all_results.append(staff)

                    headline = (
                        staff.iloc[0]["headline"]
                        if "headline" in staff.columns
                        else ""
                    )
                    print(f"Found: {staff.iloc[0]['name']} - {headline}")
                else:
                    print(f"No LinkedIn match found for {search_name}")

                time.sleep(session_sleep_seconds)

            except Exception as exc:
                print(f"Error searching for {search_name}: {exc}")

        if not all_results:
            print("\nNo data was found. Please check session.pkl or search terms.")
            return None

        final_df = pd.concat(all_results, ignore_index=True)

        if output_file:
            output_path = Path(output_file)
            if not output_path.is_absolute():
                output_path = Path(settings.output_dir) / output_path
        else:
            output_name = f"{input_path.stem}_linkedin_enriched.csv"
            output_path = Path(settings.output_dir) / output_name

        output_path.parent.mkdir(parents=True, exist_ok=True)
        final_df.to_csv(output_path, index=False, encoding="utf-8")

        print(f"\nSuccessfully created {output_path} with full LinkedIn data.")
        return final_df, output_path