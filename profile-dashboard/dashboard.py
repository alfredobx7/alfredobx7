import json
import sys
from datetime import date, datetime
from itertools import groupby
from pathlib import Path
from string import Template
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

HOME_TIMEZONE = ZoneInfo("Europe/Stockholm")
MAX_NAME_LENGTH = 30
NO_ACTIVITY = '<text x="24" y="328" class="muted">No recent releases or pull requests</text>'

THEMES = {
    "dark": "--panel:#0a0a0a;--border:#262626;--text:#f0f0f0;--muted:#8f8f8f;--accent:#ff4d2e",
    "light": "--panel:#ffffff;--border:#d1d9e0;--text:#1f2328;--muted:#59636e;--accent:#cf2a0e",
}


def short_date(day):
    return f"{day:%b} {day.day}"


def calculate_records(days):
    best = max(days, key=lambda day: (day["count"], day["date"]))
    year = days[-1]["date"][:4]
    streaks = [len(list(run)) for active, run in groupby(days, lambda day: day["count"] > 0) if active]
    return {
        "streak": max(streaks, default=0),
        "best_count": f"{best['count']:,}",
        "best_date": f"{short_date(date.fromisoformat(best['date']))}, {best['date'][:4]}",
        "year": year,
        "year_total": f"{sum(day['count'] for day in days if day['date'].startswith(year)):,}",
    }


def describe_event(event):
    payload = event["payload"]
    match event["type"], payload.get("action") or payload.get("ref_type"):
        case "PullRequestEvent", "opened" | "merged" as verb:
            return verb, f"PR #{payload['number']}"
        case "ReleaseEvent", "published":
            return "released", payload["release"]["tag_name"]
        case "CreateEvent", "tag":
            return "tagged", payload["ref"]
        case "PublicEvent", _:
            return "open-sourced", "repository"


def latest_activities(events, limit=5):
    latest = {}
    for event in sorted(events, key=lambda event: event["created_at"], reverse=True):
        if description := describe_event(event):
            verb, target = description
            repository = event["repo"]["name"].split("/")[-1]
            local_time = datetime.fromisoformat(event["created_at"]).astimezone(HOME_TIMEZONE)
            latest.setdefault((repository, target), (verb, local_time))
    return [
        (verb, target[:MAX_NAME_LENGTH], repository[:MAX_NAME_LENGTH], short_date(day))
        for (repository, target), (verb, day) in latest.items()
    ][:limit]


def activity_line(index, activity):
    verb, target, repository, day = map(escape, activity)
    y = 328 + index * 32
    return (
        f'<g class="line" style="animation-delay:{0.3 + index * 0.25:.2f}s"><text x="24" y="{y}" class="entry">&gt; '
        f'<tspan class="verb">{verb}</tspan> {target} in <tspan class="repository">{repository}</tspan></text>'
        f'<text x="856" y="{y}" class="muted" text-anchor="end">{day}</text></g>'
    )


def render_dashboard(profile, theme):
    lines = [activity_line(*entry) for entry in enumerate(latest_activities(profile["events"]))] or [NO_ACTIVITY]
    return Template(Path(__file__).with_name("dashboard.svg").read_text(encoding="utf-8")).substitute(
        calculate_records(profile["contributions"]),
        theme=THEMES[theme],
        activity="".join(lines),
        cursor_y=315 + len(lines) * 32,
    )


if __name__ == "__main__":
    profile_path, output_folder = map(Path, sys.argv[1:])
    for theme in THEMES:
        svg = render_dashboard(json.loads(profile_path.read_text(encoding="utf-8")), theme)
        (output_folder / f"dashboard-{theme}.svg").write_text(svg, encoding="utf-8")
