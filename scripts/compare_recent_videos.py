"""
Vergleicht die letzten 5 Uploads mit den 5 davor (Lebenszeit-Kennzahlen pro Video).

Beispiel:
  python scripts/compare_recent_videos.py
"""
from __future__ import annotations

import json
import sys
from datetime import date

from googleapiclient.discovery import build

from yt_auth import get_credentials


def fetch_upload_order(youtube, limit: int) -> list[tuple[str, str]]:
    ch = youtube.channels().list(part="contentDetails", mine=True).execute()
    if not ch.get("items"):
        print("Kein Kanal gefunden (mine=True).", file=sys.stderr)
        sys.exit(1)
    uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    out: list[tuple[str, str]] = []
    page_token = None
    while len(out) < limit:
        need = min(50, limit - len(out))
        pl = (
            youtube.playlistItems()
            .list(
                part="snippet",
                playlistId=uploads,
                maxResults=need,
                pageToken=page_token,
            )
            .execute()
        )
        for it in pl.get("items", []):
            sn = it["snippet"]
            vid = sn["resourceId"]["videoId"]
            title = sn.get("title") or vid
            out.append((vid, title))
            if len(out) >= limit:
                break
        page_token = pl.get("nextPageToken")
        if not page_token:
            break
    return out


def analytics_by_video(
    yt_analytics, video_ids: list[str]
) -> dict[str, dict[str, float | int]]:
    if not video_ids:
        return {}
    filt = ",".join(video_ids)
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
    idx = {name: i for i, name in enumerate(headers)}
    by_id: dict[str, dict[str, float | int]] = {}
    for row in rows:
        vid = row[idx["video"]]
        by_id[vid] = {
            "views": int(row[idx["views"]]),
            "estimatedMinutesWatched": int(row[idx["estimatedMinutesWatched"]]),
            "averageViewDuration": int(row[idx["averageViewDuration"]]),
        }
    return by_id


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except OSError:
            pass
    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)
    yt_analytics = build("youtubeanalytics", "v2", credentials=creds)

    ordered = fetch_upload_order(youtube, 10)
    if len(ordered) < 10:
        print(
            f"Nur {len(ordered)} Video(s) im Kanal.",
            file=sys.stderr,
        )
        if len(ordered) < 2:
            sys.exit(1)

    last5 = ordered[:5]
    prev5 = ordered[5:10] if len(ordered) >= 10 else ordered[5:]

    all_ids = [v for v, _ in last5] + [v for v, _ in prev5]
    stats = analytics_by_video(yt_analytics, all_ids)

    def summarize(pairs: list[tuple[str, str]]) -> dict[str, float]:
        total_views = 0
        total_min = 0
        n = len(pairs)
        for vid, _ in pairs:
            s = stats.get(vid, {"views": 0, "estimatedMinutesWatched": 0})
            total_views += int(s["views"])
            total_min += int(s["estimatedMinutesWatched"])
        return {
            "videos": n,
            "sum_views": float(total_views),
            "sum_minutes": float(total_min),
            "avg_views_per_video": total_views / n if n else 0.0,
            "avg_minutes_per_video": total_min / n if n else 0.0,
        }

    s_last = summarize(last5)
    s_prev = summarize(prev5) if prev5 else None

    result = {
        "basis": "Lebenszeit-Kennzahlen (Analytics, gefiltert auf diese Video-IDs)",
        "letzte_5_uploads": [{"video_id": v, "titel": t} for v, t in last5],
        "vorherige_5_uploads": [{"video_id": v, "titel": t} for v, t in prev5],
        "kennzahlen_pro_video": {
            vid: stats.get(vid) for vid, _ in last5 + prev5
        },
        "aggregat_letzte_5": s_last,
        "aggregat_vorherige_5": s_prev,
    }

    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
