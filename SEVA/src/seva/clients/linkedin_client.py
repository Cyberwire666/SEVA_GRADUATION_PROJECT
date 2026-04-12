from staffspy import LinkedInAccount

from seva.config import settings
from seva.exceptions import ConfigurationError


class LinkedInClient:
    def scrape_staff(
        self,
        company_name: str,
        search_term: str,
        location: str = "",
        max_results: int = 50,
    ):
        try:
            account = LinkedInAccount(
                session_file=settings.linkedin_session_file,
                log_level=1,
            )
        except Exception as exc:
            raise ConfigurationError(
                "LinkedIn session is invalid or expired. "
                f"Delete '{settings.linkedin_session_file}' and create a new session."
            ) from exc

        try:
            return account.scrape_staff(
                company_name=company_name,
                search_term=search_term,
                location=location,
                extra_profile_data=True,
                max_results=max_results,
            )
        except Exception as exc:
            raise ConfigurationError(
                "LinkedIn scraping failed. Check your session file and login status."
            ) from exc