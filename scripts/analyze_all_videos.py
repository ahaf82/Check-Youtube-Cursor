"""
Alle Kanal-Videos: Themen, Aufrufe, Watchtime (Lebenszeit-Analytics).

Beispiel:
  python scripts/analyze_all_videos.py
  python scripts/analyze_all_videos.py > output/analyze_output.json
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import date
from typing import Any

from googleapiclient.discovery import build

from yt_auth import get_credentials

THEME_RULES: list[tuple[str, str]] = [
    (r"gemini basics|gemini am handy|quick actions|sneak peek", "Gemini Basics / Mobile"),
    (r"\bgemini\b|google ai", "KI / Gemini & Google AI"),
    (r"chatgpt|claude|gpt\b|openai", "KI / ChatGPT, Claude & Co."),
    (r"github|versionierung|repo", "GitHub & Ordnung"),
    (r"\byoutube\b|abonnent|kassensturz|strategie", "Kanal & YouTube-Strategie"),
    (r"cursor\b|vscode|entwickl", "Tools / Dev & KI-IDE"),
    (r"android(?!.*alphabet)", "Mobile / Android"),
    (r"google maps|\bmaps\b", "Mobile / Android & Maps"),
    (r"diktier|speech|tastatur|sprach", "Mobile / Sprache & Input"),
    (r"chrome|extension|architect", "Browser & Extensions"),
    (r"serb|serbien|serbisch", "Sprache & Region (Serbisch)"),
    (r"kufstein|tirol|ruhr|polen|pott|wurst|maggi|leberk|gasthof|ei\?", "Lifestyle / Regional"),
    (r"maus|grill", "Lifestyle / Kurzclips"),
    (r"january|shorts|#shorts", "Shorts / Unsortiert"),
]


def assign_theme(title: str, tags: list[str] | None) -> str:
    blob = (title or "") + " " + " ".join(tags or [])
    low = blob.lower()
    for pattern, name in THEME_RULES:
        if re.search(pattern, low, re.IGNORECASE):
            return name
    if tags:
        t0 = tags[0].strip()
        if len(t0) <= 35:
            return t0
    return "Sonstiges / Allgemein"


def fetch_all_uploads(youtube) -> list[dict[str, Any]]:
    ch = youtube.channels().list(part="contentDetails", mine=True).execute()
    if not ch.get("items"):
        sys.exit("Kein Kanal (mine=True).")
    uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items: list[dict[str, Any]] = []
    page_token = None
    while True:
        pl = (
            youtube.playlistItems()
            .list(
                part="snippet",
                playlistId=uploads,
                maxResults=50,
                pageToken=page_token,
            )
            .execute()
        )
        for it in pl.get("items", []):
            sn = it["snippet"]
            items.append(
                {
                    "video_id": sn["resourceId"]["videoId"],
                    "title": sn.get("title") or "",
                    "published_at": sn.get("publishedAt") or "",
                }
            )
        page_token = pl.get("nextPageToken")
        if not page_token:
            break
    return items


def enrich_snippets(youtube, video_ids: list[str]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i : i + 50]
        resp = (
            youtube.videos()
            .list(part="snippet", id=",".join(chunk))
            .execute()
        )
        for it in resp.get("items", []):
            sn = it.get("snippet") or {}
            vid = it["id"]
            tags = sn.get("tags") or []
            out[vid] = {
                "tags": tags,
                "description": (sn.get("description") or "")[:500],
            }
    return out


def analytics_by_video_batched(
    yt_analytics, video_ids: list[str], chunk: int = 200
) -> dict[str, dict[str, int]]:
    merged: dict[str, dict[str, int]] = {}
    for i in range(0, len(video_ids), chunk):
        part = video_ids[i : i + chunk]
        filt = ",".join(part)
        report = (
            yt_analytics.reports()
            .query(
                ids="channel==MINE",
                startDate="2010-01-01",
                endDate=date.today().isoformat(),
                metrics="views,estimatedMinutesWatched,averageViewDuration",
                dimensions="video",
                filters=f"video=={filt}",
            )
            .execute()
        )
        rows = report.get("rows") or []
        headers = [h["name"] for h in report.get("columnHeaders", [])]
        idx = {name: j for j, name in enumerate(headers)}
        for row in rows:
            vid = row[idx["video"]]
            merged[vid] = {
                "views": int(row[idx["views"]]),
                "estimatedMinutesWatched": int(row[idx["estimatedMinutesWatched"]]),
                "averageViewDuration": int(row[idx["averageViewDuration"]]),
            }
    return merged


def aggregate_by_theme(rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    agg: dict[str, dict[str, float]] = defaultdict(
        lambda: {"videos": 0, "sum_views": 0.0, "sum_minutes": 0.0}
    )
    for r in rows:
        th = r["theme"]
        agg[th]["videos"] += 1
        agg[th]["sum_views"] += float(r["views"])
        agg[th]["sum_minutes"] += float(r["estimatedMinutesWatched"])
    return dict(agg)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except OSError:
            pass

    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)
    yt_analytics = build("youtubeanalytics", "v2", credentials=creds)

    uploads = fetch_all_uploads(youtube)
    ids = [u["video_id"] for u in uploads]
    snippets = enrich_snippets(youtube, ids)
    stats = analytics_by_video_batched(yt_analytics, ids)

    rows: list[dict[str, Any]] = []
    for u in uploads:
        vid = u["video_id"]
        sn = snippets.get(vid, {})
        tags = sn.get("tags") or []
        st = stats.get(vid, {})
        views = int(st.get("views", 0))
        mins = int(st.get("estimatedMinutesWatched", 0))
        avg_d = int(st.get("averageViewDuration", 0))
        theme = assign_theme(u["title"], tags)
        rows.append(
            {
                "video_id": vid,
                "title": u["title"],
                "published_at": u["published_at"],
                "theme": theme,
                "tags": tags[:8],
                "views": views,
                "estimatedMinutesWatched": mins,
                "averageViewDuration": avg_d,
            }
        )

    by_theme = aggregate_by_theme(rows)
    by_views = sorted(rows, key=lambda x: x["views"], reverse=True)
    by_watchtime = sorted(
        rows, key=lambda x: x["estimatedMinutesWatched"], reverse=True
    )
    by_theme_sorted = sorted(
        by_theme.items(),
        key=lambda kv: kv[1]["sum_minutes"],
        reverse=True,
    )

    report = {
        "meta": {
            "basis": "Lebenszeit-Kennzahlen (Analytics), Themen heuristisch aus Titel + Tags",
            "video_count": len(rows),
        },
        "nach_thema_aggregiert": {k: v for k, v in by_theme_sorted},
        "sortiert_nach_aufrufen": by_views,
        "sortiert_nach_watchtime": by_watchtime,
        "alle_videos_mit_thema": sorted(rows, key=lambda x: x["published_at"], reverse=True),
    }

    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
