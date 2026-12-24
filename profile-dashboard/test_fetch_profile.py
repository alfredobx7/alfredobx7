import re
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from fetch_profile import fetch_contributions, query_user

WORKFLOW = Path(__file__).parents[1] / ".github/workflows/profile-images.yml"


def calendar(**counts_by_day):
    days = [{"date": day.strip("d").replace("_", "-"), "contributionCount": count} for day, count in counts_by_day.items()]
    return {"contributionCalendar": {"weeks": [{"contributionDays": days}]}}


def years_answer(years):
    return {"data": {"user": {"contributionsCollection": {"contributionYears": years}}}}


class FetchContributionsTest(unittest.TestCase):
    @patch("fetch_profile.call_github")
    def test_joins_years_in_date_order_and_drops_future_days(self, call_github):
        calendars = {
            "year2026": calendar(d2026_01_01=2, d2026_01_02=0, d2026_01_03=0),
            "year2025": calendar(d2025_12_31=1),
        }
        call_github.side_effect = [years_answer([2026, 2025]), {"data": {"user": calendars}}]
        self.assertEqual(
            fetch_contributions("alfredobx7", datetime.fromisoformat("2026-01-02T12:00:00Z")),
            [
                {"date": "2025-12-31", "count": 1},
                {"date": "2026-01-01", "count": 2},
                {"date": "2026-01-02", "count": 0},
            ],
        )

    @patch("fetch_profile.call_github")
    def test_asks_for_years_without_contributions_too(self, call_github):
        call_github.side_effect = [years_answer([2024]), {"data": {"user": {}}}]
        fetch_contributions("alfredobx7", datetime.fromisoformat("2026-01-01T12:00:00Z"))
        query = call_github.call_args.args[1]["query"]
        for year in (2024, 2025, 2026):
            period = f'from: "{year}-01-01T00:00:00Z", to: "{year}-12-31T23:59:59Z"'
            self.assertIn(f"year{year}: contributionsCollection({period})", query)

    @patch("fetch_profile.call_github")
    def test_keeps_the_new_day_right_after_midnight_in_sweden(self, call_github):
        calendars = {"year2026": calendar(d2026_01_01=5)}
        call_github.side_effect = [years_answer([2026]), {"data": {"user": calendars}}]
        days = fetch_contributions("alfredobx7", datetime.fromisoformat("2025-12-31T23:30:00Z"))
        self.assertEqual(days, [{"date": "2026-01-01", "count": 5}])

    @patch("fetch_profile.call_github", return_value={"errors": [{"message": "nope"}]})
    def test_rejected_query_stops_the_run(self, call_github):
        with self.assertRaises(RuntimeError):
            query_user("alfredobx7", "login")


class ScheduleTest(unittest.TestCase):
    def test_images_are_redrawn_every_hour_of_every_day(self):
        cron = re.search(r'cron: "([^"]+)"', WORKFLOW.read_text(encoding="utf-8")).group(1)
        self.assertEqual(
            cron.split()[1:],
            ["*", "*", "*", "*"],
            "A daily run shows old numbers, because GitHub starts it hours late. Keep every hour in profile-images.yml.",
        )


if __name__ == "__main__":
    unittest.main()
