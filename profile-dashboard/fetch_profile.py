import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from dashboard import HOME_TIMEZONE


def call_github(path, body=None):
    request = Request(
        f"https://api.github.com{path}",
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def query_user(username, fields):
    query = f"query($login: String!) {{ user(login: $login) {{ {fields} }} }}"
    answer = call_github("/graphql", {"query": query, "variables": {"login": username}})
    if "errors" in answer:
        raise RuntimeError(f"GitHub rejected the query: {answer['errors']}")
    return answer["data"]["user"]


def calendar_field(year):
    period = f'from: "{year}-01-01T00:00:00Z", to: "{year}-12-31T23:59:59Z"'
    days = "contributionCalendar { weeks { contributionDays { date contributionCount } } }"
    return f"year{year}: contributionsCollection({period}) {{ {days} }}"


def fetch_contributions(username, now):
    today = now.astimezone(HOME_TIMEZONE).date()
    active_years = query_user(username, "contributionsCollection { contributionYears }")
    first_year = min(active_years["contributionsCollection"]["contributionYears"], default=today.year)
    calendars = query_user(username, " ".join(map(calendar_field, range(first_year, today.year + 1))))
    counts = {
        day["date"]: day["contributionCount"]
        for calendar in calendars.values()
        for week in calendar["contributionCalendar"]["weeks"]
        for day in week["contributionDays"]
    }
    return [{"date": day, "count": counts[day]} for day in sorted(counts) if day <= today.isoformat()]


def main():
    username, output_path = sys.argv[1:]
    profile = {
        "contributions": fetch_contributions(username, datetime.now(timezone.utc)),
        "events": call_github(f"/users/{username}/events/public?per_page=100"),
    }
    Path(output_path).write_text(json.dumps(profile), encoding="utf-8")


if __name__ == "__main__":
    main()
