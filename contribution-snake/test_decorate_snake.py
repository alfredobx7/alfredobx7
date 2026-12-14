import re
import unittest
from datetime import date

from decorate_snake import (
    decorate,
    month_label_columns,
    read_grid_cells,
    week_start_of_each_column,
    widen_canvas,
)

WEEKS_IN_GRID = 53


def fake_snake_svg(days_in_last_column):
    cells = []
    for column in range(WEEKS_IN_GRID):
        rows = days_in_last_column if column == WEEKS_IN_GRID - 1 else 7
        for row in range(rows):
            cells.append(f'<rect class="c" x="{2 + 16 * column}" y="{2 + 16 * row}" rx="2" ry="2"/>')
    return (
        '<svg viewBox="-16 -32 880 192" width="880" height="192" xmlns="http://www.w3.org/2000/svg">'
        "<style>:root{--cs:#00f0ff}.s{fill:var(--cs)}</style>"
        + "".join(cells)
        + '<rect class="s s0" x="0.8" y="0.8" width="14.4" height="14.4"/></svg>'
    )


MONDAY_2026_12_14 = date(2026, 12, 14)


class GridDatesTest(unittest.TestCase):
    def test_last_column_starts_on_the_sunday_of_the_last_day(self):
        cells = read_grid_cells(fake_snake_svg(days_in_last_column=2))
        week_starts = week_start_of_each_column(cells, MONDAY_2026_12_14)
        self.assertEqual(len(week_starts), WEEKS_IN_GRID)
        self.assertEqual(week_starts[-1], date(2026, 12, 13))
        self.assertEqual(week_starts[0], date(2025, 12, 14))

    def test_grid_ending_before_today_uses_the_last_matching_weekday(self):
        cells = read_grid_cells(fake_snake_svg(days_in_last_column=1))
        week_starts = week_start_of_each_column(cells, MONDAY_2026_12_14)
        self.assertEqual(week_starts[-1], date(2026, 12, 13))

    def test_grid_ending_one_day_after_today_is_not_moved_a_week_back(self):
        cells = read_grid_cells(fake_snake_svg(days_in_last_column=3))
        week_starts = week_start_of_each_column(cells, MONDAY_2026_12_14)
        self.assertEqual(week_starts[-1], date(2026, 12, 13))

    def test_full_last_column_ending_on_saturday(self):
        cells = read_grid_cells(fake_snake_svg(days_in_last_column=7))
        week_starts = week_start_of_each_column(cells, date(2026, 12, 20))
        self.assertEqual(week_starts[-1], date(2026, 12, 13))

    def test_week_starts_cross_a_leap_day(self):
        cells = read_grid_cells(fake_snake_svg(days_in_last_column=2))
        week_starts = week_start_of_each_column(cells, date(2028, 3, 6))
        leap_week = week_starts.index(date(2028, 2, 27))
        self.assertEqual(week_starts[leap_week + 1], date(2028, 3, 5))


class MonthLabelsTest(unittest.TestCase):
    def test_labels_follow_github_order_from_dec_to_dec(self):
        cells = read_grid_cells(fake_snake_svg(days_in_last_column=2))
        names = [name for _, name in month_label_columns(week_start_of_each_column(cells, MONDAY_2026_12_14))]
        self.assertEqual(names, ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])

    def test_month_is_placed_on_the_first_week_starting_in_it(self):
        cells = read_grid_cells(fake_snake_svg(days_in_last_column=2))
        week_starts = week_start_of_each_column(cells, MONDAY_2026_12_14)
        columns = dict((name, column) for column, name in month_label_columns(week_starts[:10]))
        self.assertEqual(week_starts[columns["Jan"]], date(2026, 1, 4))

    def test_label_too_close_to_the_next_one_is_dropped(self):
        week_starts = [date(2026, 1, 25), date(2026, 2, 1), date(2026, 2, 8), date(2026, 2, 15)]
        self.assertEqual(month_label_columns(week_starts), [(1, "Feb")])


class DecorateTest(unittest.TestCase):
    def test_adds_month_and_weekday_labels(self):
        result = decorate(fake_snake_svg(2), "dark", MONDAY_2026_12_14, glow=False)
        labels = re.findall(r'<text class="lbl"[^>]*>(\w+)</text>', result)
        self.assertIn("Jan", labels)
        self.assertEqual(labels[-3:], ["Mon", "Wed", "Fri"])

    def test_widens_canvas_to_fit_labels(self):
        result = widen_canvas(fake_snake_svg(2))
        self.assertIn('viewBox="-48 -40 912 200" width="912" height="200"', result)

    def test_glow_is_only_added_when_asked(self):
        self.assertIn("drop-shadow", decorate(fake_snake_svg(2), "dark", MONDAY_2026_12_14, glow=True))
        self.assertNotIn("drop-shadow", decorate(fake_snake_svg(2), "dark", MONDAY_2026_12_14, glow=False))

    def test_label_color_follows_theme(self):
        self.assertIn("fill:#8b949e", decorate(fake_snake_svg(2), "dark", MONDAY_2026_12_14, glow=False))
        self.assertIn("fill:#59636e", decorate(fake_snake_svg(2), "light", MONDAY_2026_12_14, glow=False))

    def test_svg_without_viewbox_is_rejected(self):
        with self.assertRaises(ValueError):
            widen_canvas('<svg width="1" height="1"></svg>')

    def test_real_snk_cell_and_snake_markup_is_read(self):
        real_fragment = (
            '<svg viewBox="-16 -32 880 192" width="880" height="192"><style>:root{--cs:#0ff}</style>'
            '<rect class="c" x="2" y="2" rx="2" ry="2"/><rect class="c c2h" x="18" y="2" rx="2" ry="2"/>'
            '<rect class="u u0" height="12" width="559.7" x="0.0" y="144"/>'
            '<rect class="s s0" x="0.8" y="0.8" width="14.4" height="14.4" rx="4.5" ry="4.5"/></svg>'
        )
        self.assertEqual(read_grid_cells(real_fragment), [(2, 2), (18, 2)])

    def test_svg_without_cells_is_rejected(self):
        with self.assertRaises(ValueError):
            decorate('<svg viewBox="0 0 1 1" width="1" height="1"><style></style></svg>', "dark", MONDAY_2026_12_14, glow=False)


if __name__ == "__main__":
    unittest.main()
