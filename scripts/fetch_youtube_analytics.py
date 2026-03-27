"""
Lädt YouTube Analytics (u. a. Watchtime) per OAuth2.

Beispiele:
  python scripts/fetch_youtube_analytics.py
  python scripts/fetch_youtube_analytics.py --days 90
"""
from __future__ import annotations

import argparse
import json
from datetime import date, timedelta

from googleapiclient.discovery import build

from yt_auth import get_credentials


def main() -> None:
    parser = argparse.ArgumentParser(description="YouTube Analytics Report (Kanal)")
    parser.add_argument(
        "--days",
        type=int,
        default=28,
        help="Anzahl der Tage rückwärts ab heute (Standard: 28). Für ca. 3 Monate: 90",
    )
    args = parser.parse_args()

    creds = get_credentials()
    yt_analytics = build("youtubeanalytics", "v2", credentials=creds)

    end = date.today()
    start = end - timedelta(days=max(1, args.days))

    report = (
        yt_analytics.reports()
        .query(
            ids="channel==MINE",
            startDate=start.isoformat(),
            endDate=end.isoformat(),
            metrics="estimatedMinutesWatched,views,averageViewDuration,averageViewPercentage",
        )
        .execute()
    )

    print("Zeitraum:", start, "bis", end)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
