import asyncio

from twscrape import API, gather
from twscrape.logger import set_log_level

from seva.config import settings
from seva.exceptions import ConfigurationError


class TwitterClient:
    async def scrape_tweets_async(self, query: str, limit: int = 20):
        if not all(
            [
                settings.tw_username,
                settings.tw_password,
                settings.tw_email,
                settings.tw_email_password,
            ]
        ):
            raise ConfigurationError(
                "TW_USERNAME / TW_PASSWORD / TW_EMAIL / TW_EMAIL_PASSWORD "
                "must be set in .env for X scraping."
            )

        set_log_level("INFO")

        api = API()
        print("[X] Adding account to pool...")
        await api.pool.add_account(
            settings.tw_username,
            settings.tw_password,
            settings.tw_email,
            settings.tw_email_password,
        )
        await api.pool.login_all()

        print(f"[X] Searching for: {query!r}, limit={limit}")
        tweets = await gather(api.search(query, limit=limit))
        print(f"[X] Got {len(tweets)} tweets.")
        return tweets

    def scrape_tweets(self, query: str, limit: int = 20):
        return asyncio.run(self.scrape_tweets_async(query, limit=limit))