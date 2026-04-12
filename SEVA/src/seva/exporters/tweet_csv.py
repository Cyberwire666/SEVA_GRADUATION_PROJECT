from pathlib import Path

import pandas as pd

from seva.config import settings


def save_tweets_to_csv(tweets, filename: str) -> Path:
    output_dir = Path(settings.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / filename

    rows = []
    for tweet in tweets:
        rows.append(
            {
                "id": tweet.id,
                "username": getattr(tweet.user, "username", ""),
                "name": getattr(tweet.user, "displayname", ""),
                "created_at": tweet.date,
                "content": tweet.rawContent,
                "like_count": tweet.likeCount,
                "retweet_count": tweet.retweetCount,
                "reply_count": tweet.replyCount,
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(file_path, index=False, encoding="utf-8")
    print(f"\n[CSV] X/Twitter keyword results exported to {file_path}\n")
    return file_path