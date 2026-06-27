"""
reddit_narrative.py — collect r/wallstreetbets + r/stocks + r/investing chatter
for a ticker and run it through the narrative core.

STATUS: BLOCKED-ON-CREDS (forward-collection only; no free history)
------------------------------------------------------------------
The official Reddit API (via PRAW) needs an app's client id + secret. Those are
NOT in .env, so this collector raises a clear blocker until they are added. Once
they are, it RUNS LIVE — but only forward: it can pull *current* top posts and
comments, not a back-history.

PUSHSHIFT-HISTORY-DEAD CAVEAT
-----------------------------
There is no free Reddit historical archive anymore. Pushshift — the service that
used to expose years of Reddit posts/comments for free — was cut off from the
public after Reddit's 2023 API change and now serves only Reddit moderators. The
official API only returns *recent/top* listings, not a date-ranged backfill. So
even with credentials, this is a real-time forward collector: you accumulate a
crowd record going forward, you cannot reconstruct 2020-2023 for a backtest.

UNBLOCK PATH
------------
1. Log in at https://www.reddit.com/prefs/apps and click "create another app".
2. Choose type "script". Note the client id (under the app name) and the secret.
3. Add to .env:
       REDDIT_CLIENT_ID=...
       REDDIT_CLIENT_SECRET=...
       REDDIT_USER_AGENT=trading-bot-research:narrative:v1 (by /u/yourname)
   (user agent is optional; a sane default is used if absent.)
4. Re-run. collect_reddit_narrative("AAPL") will then return a live read.
"""

import os

from dotenv import load_dotenv

from modules.live.narrative_core import analyze_narrative

SUBREDDITS = ["wallstreetbets", "stocks", "investing"]
DEFAULT_UA = "trading-bot-research:narrative:v1 (forward-collection)"


def _client():
    """Build a read-only PRAW client, or raise a clear creds blocker."""
    load_dotenv(".env", override=True)
    cid = os.getenv("REDDIT_CLIENT_ID")
    secret = os.getenv("REDDIT_CLIENT_SECRET")
    if not cid or not secret:
        raise RuntimeError(
            "BLOCKED-ON-CREDS: REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET are not in .env, "
            "so the Reddit collector cannot run. UNBLOCK: create a 'script' app at "
            "https://www.reddit.com/prefs/apps, then add REDDIT_CLIENT_ID, "
            "REDDIT_CLIENT_SECRET (and optionally REDDIT_USER_AGENT) to .env. "
            "Note: this only enables FORWARD collection — Pushshift's free historical "
            "archive is dead since Reddit's 2023 API change, so no back-history / no "
            "backtest is possible.")

    import praw
    return praw.Reddit(
        client_id=cid,
        client_secret=secret,
        user_agent=os.getenv("REDDIT_USER_AGENT", DEFAULT_UA),
        check_for_async=False,
    )


def collect_texts(ticker: str, posts_per_sub: int = 8, comments_per_post: int = 5) -> list[str]:
    """Pull current top posts (+ a few top comments) mentioning `ticker` across
    the three subreddits. Returns a flat list of texts for the narrative core.

    This is a CURRENT snapshot — Reddit's API has no free date-ranged history."""
    reddit = _client()
    query = f"{ticker} OR ${ticker}"
    texts: list[str] = []
    for sub in SUBREDDITS:
        try:
            submissions = reddit.subreddit(sub).search(
                query, sort="hot", time_filter="week", limit=posts_per_sub)
        except Exception as e:  # surface the real Reddit error verbatim
            raise RuntimeError(f"Reddit search failed in r/{sub}: {e!r}") from e
        for s in submissions:
            head = s.title + (("\n" + s.selftext) if getattr(s, "selftext", "") else "")
            texts.append(f"(r/{sub}) {head}")
            try:
                s.comments.replace_more(limit=0)
                for c in s.comments[:comments_per_post]:
                    if getattr(c, "body", "").strip():
                        texts.append(f"(r/{sub} comment) {c.body}")
            except Exception:
                pass  # comments are best-effort; the post text already counts
    return texts


def collect_reddit_narrative(ticker: str, date: str | None = None, **kw) -> dict:
    """Collect Reddit crowd text for `ticker` and score it via the narrative core.
    Raises BLOCKED-ON-CREDS until Reddit app credentials are in .env."""
    texts = collect_texts(ticker, **kw)
    if not texts:
        raise RuntimeError(
            f"Reddit returned no posts for {ticker} across {SUBREDDITS}. No fabrication: "
            f"nothing to score. (Credentials work, but the search was empty this week.)")
    result = analyze_narrative(ticker, texts, date=date)
    result["_platform"] = "reddit"
    return result


if __name__ == "__main__":
    import sys
    tk = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    print(collect_reddit_narrative(tk))
