"""
twitter_narrative.py — BEST-EFFORT $CASHTAG scrape via snscrape, then narrative
core.

STATUS: BLOCKED (snscrape is largely broken since Twitter's 2023 API lockdown)
-----------------------------------------------------------------------------
snscrape used to scrape Twitter/X without an API key. Since X locked down its
public/guest endpoints in 2023, snscrape's Twitter module fails for most users —
typically with a "4 requests to ... failed, giving up" / blocked-guest-token
error, or it simply returns nothing. There is no free, reliable, key-less
Twitter history or live stream anymore. The official X API that replaced it is
paid and gated.

This module therefore ATTEMPTS the scrape briefly and, when it fails (the common
case), documents the verbatim error and gives up. It never fabricates tweets.

ALTERNATIVE
-----------
If you have paid X API v2 access, swap collect_texts() to call it. Otherwise this
platform is unavailable for both history and live, and the meta-strategy simply
runs on whatever other platforms are available.
"""

from modules.live.narrative_core import analyze_narrative

MAX_TWEETS = 40


def collect_texts(ticker: str, max_tweets: int = MAX_TWEETS) -> list[str]:
    """ATTEMPT a $CASHTAG scrape via snscrape. Returns texts on the rare success;
    raises RuntimeError with the verbatim error on the common failure."""
    query = f"${ticker} lang:en"
    try:
        import snscrape.modules.twitter as sntwitter
    except Exception as e:
        raise RuntimeError(
            f"BLOCKED: snscrape twitter module unimportable: {e!r}. snscrape's Twitter "
            f"path has been broken since X's 2023 API lockdown.") from e

    texts: list[str] = []
    try:
        scraper = sntwitter.TwitterSearchScraper(query)
        for i, tweet in enumerate(scraper.get_items()):
            if i >= max_tweets:
                break
            content = getattr(tweet, "rawContent", None) or getattr(tweet, "content", "")
            if content:
                texts.append(f"(twitter) {content}")
    except Exception as e:
        raise RuntimeError(
            f"BLOCKED: snscrape failed for ${ticker}: {e!r}. This is expected — "
            f"snscrape's Twitter scraping has been largely non-functional since X's "
            f"2023 API lockdown, and there is no free key-less replacement. "
            f"No fabrication: nothing is returned.") from e

    if not texts:
        raise RuntimeError(
            f"BLOCKED: snscrape returned 0 tweets for ${ticker} (silent block — the "
            f"common post-2023 outcome). No fabrication.")
    return texts


def collect_twitter_narrative(ticker: str, date: str | None = None, **kw) -> dict:
    """Best-effort: scrape $CASHTAG and score it. Raises BLOCKED in the common case."""
    texts = collect_texts(ticker, **kw)
    result = analyze_narrative(ticker, texts, date=date)
    result["_platform"] = "twitter"
    return result


if __name__ == "__main__":
    import sys
    tk = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    try:
        print(collect_twitter_narrative(tk))
    except RuntimeError as e:
        print(f"BLOCKED:\n{e}")
