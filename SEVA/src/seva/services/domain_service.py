from seva.clients import SerpApiClient, WikipediaClient
from seva.constants import JOB_KEYWORDS
from seva.models import Employee
from seva.parsers import (
    parse_github_result,
    parse_linkedin_result,
    parse_stackoverflow_result,
    parse_twitter_result,
)
from seva.utils import is_probably_person


class DomainService:
    def __init__(self) -> None:
        self.serpapi = SerpApiClient()
        self.wikipedia = WikipediaClient()

    def _search_source(
        self,
        company_name: str,
        base_query: str,
        parser,
    ) -> list[Employee]:
        employees: list[Employee] = []
        queries = [base_query] + [f'{base_query} "{kw}"' for kw in JOB_KEYWORDS]

        for query in queries:
            results = self.serpapi.search_google(query, num_results=20)
            for result in results:
                item = parser(result, company_name)
                if item:
                    employees.append(item)

        return employees

    def search_company(self, company_name: str) -> list[Employee]:
        linkedin = self._search_source(
            company_name=company_name,
            base_query=f'site:linkedin.com/in "{company_name}"',
            parser=parse_linkedin_result,
        )

        github = self._search_source(
            company_name=company_name,
            base_query=f'site:github.com "{company_name}"',
            parser=parse_github_result,
        )

        twitter = self._search_source(
            company_name=company_name,
            base_query=f'site:twitter.com "{company_name}" OR site:x.com "{company_name}"',
            parser=parse_twitter_result,
        )

        stackoverflow = self._search_source(
            company_name=company_name,
            base_query=f'site:stackoverflow.com/users "{company_name}"',
            parser=parse_stackoverflow_result,
        )

        wikipedia = self.wikipedia.search_key_people(company_name)

        all_entries = linkedin + github + twitter + stackoverflow + wikipedia
        return [item for item in all_entries if is_probably_person(item)]