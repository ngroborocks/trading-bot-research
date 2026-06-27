"""
youtube_narrative.py — pull a YouTube video transcript (keyless) and run it
through the narrative core.

STATUS: TRANSCRIPT PATH RUNS KEYLESS-LIVE; SEARCH IS BLOCKED-ON-CREDS
--------------------------------------------------------------------
Two halves with different blockers:

  - FETCHING A TRANSCRIPT is keyless. `youtube-transcript-api` scrapes the
    public caption track for a given video_id with no API key. So
    collect_from_video_id("dQw4w9WgXcQ", "AAPL") RUNS LIVE today.

  - SEARCHING for "best AAPL videos" needs a YouTube Data API v3 key
    (YOUTUBE_API_KEY). That key is NOT in .env, so the search half is
    BLOCKED-ON-CREDS. You must supply the video_id(s) yourself for now.

SURVIVORSHIP-BIAS CAVEAT (on "top-viewed" historical videos)
-----------------------------------------------------------
Even with a search key, building a historical narrative from "top-viewed" videos
is survivorship-biased: the videos that accumulated the most views are
disproportionately the ones whose call turned out right (or went viral), and
losers get deleted or buried. View counts are also as-of-now, not as-of the date
the video was posted. So a "what did YouTube think about X in 2021" reconstruction
from today's top results is not a clean contemporaneous crowd sample — it over-
represents winners. This collector is therefore a forward / point-in-time tool,
not a backtest input.

UNBLOCK PATH (search half)
--------------------------
1. Create a project at https://console.cloud.google.com and enable
   "YouTube Data API v3".
2. Create an API key, add to .env:  YOUTUBE_API_KEY=...
3. Then a search wrapper can be added; the transcript path below already works.

ANTI-FABRICATION
----------------
If a transcript is unavailable (disabled, no captions, age-restricted) this
raises with the library's verbatim error. It never invents a transcript.
"""

import os

from dotenv import load_dotenv

from modules.live.narrative_core import analyze_narrative


def fetch_transcript(video_id: str, languages=("en",)) -> str:
    """Fetch the public caption track for `video_id` (KEYLESS). Returns the
    transcript as one joined string, or raises the library's verbatim error."""
    from youtube_transcript_api import YouTubeTranscriptApi
    try:
        # youtube-transcript-api >= 1.0 uses an instance .fetch(); older uses the
        # classmethod .get_transcript(). Support both so this runs across versions.
        if hasattr(YouTubeTranscriptApi, "get_transcript"):
            segments = YouTubeTranscriptApi.get_transcript(video_id, languages=list(languages))
            return " ".join(seg["text"] for seg in segments if seg.get("text"))
        fetched = YouTubeTranscriptApi().fetch(video_id, languages=list(languages))
        return " ".join(snippet.text for snippet in fetched if getattr(snippet, "text", ""))
    except Exception as e:  # TranscriptsDisabled / NoTranscriptFound / etc.
        raise RuntimeError(
            f"BLOCKED-ON-TRANSCRIPT: could not fetch transcript for video {video_id}: "
            f"{e!r}. (No fabrication — a missing/disabled caption track is not invented.)"
        ) from e


def search_blocker() -> None:
    """Search needs a YouTube Data API v3 key; document the blocker if absent."""
    load_dotenv(".env", override=True)
    if not os.getenv("YOUTUBE_API_KEY"):
        raise RuntimeError(
            "BLOCKED-ON-CREDS: YouTube SEARCH needs a YouTube Data API v3 key "
            "(YOUTUBE_API_KEY) which is not in .env. The TRANSCRIPT path is keyless and "
            "works now — pass video_id(s) directly via collect_from_video_id(). "
            "UNBLOCK search: enable 'YouTube Data API v3' in Google Cloud Console, "
            "create an API key, add YOUTUBE_API_KEY=... to .env. Caveat: 'top-viewed' "
            "historical videos are survivorship-biased and not a clean contemporaneous "
            "crowd sample.")


def collect_from_video_id(video_id: str, ticker: str, date: str | None = None) -> dict:
    """KEYLESS-LIVE: fetch one video's transcript and score it for `ticker`."""
    transcript = fetch_transcript(video_id)
    if not transcript.strip():
        raise RuntimeError(f"Transcript for {video_id} was empty — nothing to score.")
    result = analyze_narrative(ticker, [f"(youtube transcript {video_id}) {transcript}"],
                              date=date)
    result["_platform"] = "youtube"
    result["_video_id"] = video_id
    return result


def collect_youtube_narrative(ticker: str, video_ids: list[str] | None = None,
                              date: str | None = None) -> dict:
    """Score one or more supplied video transcripts for `ticker`.

    If `video_ids` is None, raises the SEARCH blocker (no key to find videos).
    No fabrication: you must supply real video ids until a search key exists."""
    if not video_ids:
        search_blocker()  # raises BLOCKED-ON-CREDS
    transcripts = []
    for vid in video_ids:
        t = fetch_transcript(vid)
        if t.strip():
            transcripts.append(f"(youtube transcript {vid}) {t}")
    if not transcripts:
        raise RuntimeError(f"No usable transcripts among {video_ids} for {ticker}.")
    result = analyze_narrative(ticker, transcripts, date=date)
    result["_platform"] = "youtube"
    result["_video_ids"] = video_ids
    return result


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3:
        print(collect_from_video_id(sys.argv[2], sys.argv[1]))
    else:
        try:
            search_blocker()
        except RuntimeError as e:
            print(f"BLOCKED:\n{e}")
