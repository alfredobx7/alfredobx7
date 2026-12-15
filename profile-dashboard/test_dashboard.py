import unittest
from datetime import date, timedelta
from xml.dom import minidom

from dashboard import calculate_records, latest_activities, render_dashboard


def days_from(start, counts):
    return [{"date": str(start + timedelta(days=offset)), "count": count} for offset, count in enumerate(counts)]


def event(event_type, created_at, repository="alfredobx7/NoSlop", **payload):
    return {"type": event_type, "created_at": created_at, "payload": payload, "repo": {"name": repository}}


def release(**overrides):
    return event("ReleaseEvent", "2026-12-15T10:00:00Z", action="published", release={"tag_name": "v1.0.0"}, **overrides)


class RecordsTest(unittest.TestCase):
    def test_streak_breaks_on_an_empty_day_and_spans_new_year(self):
        self.assertEqual(calculate_records(days_from(date(2025, 12, 30), [1, 2, 1, 0, 5, 5]))["streak"], 3)

    def test_no_contributions_gives_no_streak(self):
        self.assertEqual(calculate_records(days_from(date(2026, 1, 1), [0, 0]))["streak"], 0)

    def test_year_total_counts_only_the_latest_year(self):
        records = calculate_records(days_from(date(2025, 12, 31), [9, 1200, 3]))
        self.assertEqual((records["year"], records["year_total"], records["best_date"]), ("2026", "1,203", "Jan 1, 2026"))


class ActivityTest(unittest.TestCase):
    def test_merged_pull_request_replaces_its_opened_event(self):
        events = [
            event("PullRequestEvent", "2026-12-15T10:00:00Z", action="opened", number=7),
            event("PullRequestEvent", "2026-12-15T11:00:00Z", action="merged", number=7),
        ]
        self.assertEqual(latest_activities(events), [("merged", "PR #7", "NoSlop", "Dec 15")])

    def test_newest_comes_first_and_the_limit_is_kept(self):
        events = [
            event("PublicEvent", "2026-11-21T10:00:00Z"),
            release(),
            event("CreateEvent", "2026-12-14T10:00:00Z", ref_type="tag", ref="v0.9.0"),
        ]
        self.assertEqual([activity[0] for activity in latest_activities(events, limit=2)], ["released", "tagged"])

    def test_branches_pushes_and_unknown_events_are_left_out(self):
        events = [
            event("CreateEvent", "2026-12-15T10:00:00Z", ref_type="branch", ref="feature"),
            event("PushEvent", "2026-12-15T10:00:00Z", ref="refs/heads/main"),
            event("GollumEvent", "2026-12-15T10:00:00Z"),
        ]
        self.assertEqual(latest_activities(events), [])

    def test_long_names_are_cut_so_they_do_not_reach_the_date(self):
        tags = [
            event("CreateEvent", "2026-12-15T10:00:00Z", "owner/" + "r" * 90, ref_type="tag", ref="t" * 90 + version)
            for version in ("1", "2")
        ]
        self.assertEqual([(len(tag), len(repo)) for _, tag, repo, _ in latest_activities(tags)], [(30, 30), (30, 30)])

    def test_date_after_midnight_in_sweden_is_the_swedish_date(self):
        winter = event("PublicEvent", "2026-12-14T23:30:00Z")
        summer = event("PublicEvent", "2026-07-14T22:30:00Z")
        self.assertEqual(latest_activities([winter])[0][-1], "Dec 15")
        self.assertEqual(latest_activities([summer])[0][-1], "Jul 15")


class RenderTest(unittest.TestCase):
    def render(self, theme="dark", events=()):
        return render_dashboard({"contributions": days_from(date(2026, 12, 14), [1200, 3]), "events": events}, theme)

    def test_both_themes_are_valid_svg_with_their_own_colors(self):
        for theme, panel_color in (("dark", "--panel:#0a0a0a"), ("light", "--panel:#ffffff")):
            svg = self.render(theme, [release()])
            minidom.parseString(svg)
            for expected in (panel_color, "1,200", "contributions on Dec 14, 2026", "contributions in 2026", "v1.0.0"):
                self.assertIn(expected, svg)

    def test_text_from_github_is_escaped(self):
        self.assertIn("&lt;script&gt;", self.render(events=[release(repository="owner/<script>")]))

    def test_works_without_any_activity(self):
        svg = self.render()
        minidom.parseString(svg)
        self.assertIn("No recent releases or pull requests", svg)


if __name__ == "__main__":
    unittest.main()
