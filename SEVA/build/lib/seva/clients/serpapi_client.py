import requests

from seva.config import settings
from seva.exceptions import ConfigurationError


class SerpApiClient:
    BASE_URL = "https://serpapi.com/search.json"

    def search_google(self, query: str, num_results: int = 20) -> list[dict]:
        if not settings.serpapi_api_key:
            raise ConfigurationError("SERPAPI_API_KEY is not set in .env")

        params = {
            "engine": "google",
            "q": query,
            "api_key": settings.serpapi_api_key,
            "num": num_results,
        }

        print(f"[SerpAPI] Query: {query}")
        response = requests.get(self.BASE_URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get("organic_results", [])