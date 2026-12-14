import argparse
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CELL_PITCH = 16
CELL_OFFSET = 2
DAYS_PER_WEEK = 7
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LABELED_WEEKDAY_ROWS = {1: "Mon", 3: "Wed", 5: "Fri"}
MIN_COLUMNS_BETWEEN_MONTH_LABELS = 3
MAX_DAYS_GRID_AHEAD_OF_TODAY = 1
MONTH_LABEL_BASELINE_Y = -24
DAY_LABEL_RIGHT_EDGE_X = -20
DAY_LABEL_BASELINE_SHIFT = 10
EXTRA_SPACE_LEFT = 32
EXTRA_SPACE_TOP = 8
LABEL_FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
LABEL_COLORS = {"dark": "#8b949e", "light": "#59636e"}
GLOW_CSS = ".s{filter:drop-shadow(0 0 3px var(--cs)) drop-shadow(0 0 8px var(--cs))}"

CELL_PATTERN = re.compile(r'<rect class="c[^"]*" x="(-?[\d.]+)" y="(-?[\d.]+)"')
VIEWBOX_PATTERN = re.compile(r'<svg viewBox="(-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+)" width="[\d.]+" height="[\d.]+"')


def read_grid_cells(svg):
    return [(round(float(x)), round(float(y))) for x, y in CELL_PATTERN.findall(svg)]


def column_of(cell_x):
    return (cell_x - CELL_OFFSET) // CELL_PITCH


def row_of(cell_y):
    return (cell_y - CELL_OFFSET) // CELL_PITCH


def sunday_based_weekday(day):
    return (day.weekday() + 1) % DAYS_PER_WEEK


def last_grid_date(cells, today):
    last_column = max(column_of(x) for x, _ in cells)
    last_row = max(row_of(y) for x, y in cells if column_of(x) == last_column)
    days_back = (sunday_based_weekday(today) - last_row + MAX_DAYS_GRID_AHEAD_OF_TODAY) % DAYS_PER_WEEK - MAX_DAYS_GRID_AHEAD_OF_TODAY
    return today - timedelta(days=days_back), last_column


def week_start_of_each_column(cells, today):
    end_date, last_column = last_grid_date(cells, today)
    last_week_start = end_date - timedelta(days=sunday_based_weekday(end_date))
    return [last_week_start - timedelta(weeks=last_column - column) for column in range(last_column + 1)]


def month_label_columns(week_starts):
    labels = [
        (column, week_start.month)
        for column, week_start in enumerate(week_starts)
        if column == 0 or week_start.month != week_starts[column - 1].month
    ]
    spaced = [
        label for label, next_label in zip(labels, labels[1:] + [None])
        if next_label is None or next_label[0] - label[0] >= MIN_COLUMNS_BETWEEN_MONTH_LABELS
    ]
    return [(column, MONTH_NAMES[month - 1]) for column, month in spaced]


def text_element(x, y, anchor, label):
    return f'<text class="lbl" x="{x}" y="{y}" text-anchor="{anchor}">{label}</text>'


def label_elements(week_starts):
    months = [
        text_element(CELL_OFFSET + column * CELL_PITCH, MONTH_LABEL_BASELINE_Y, "start", name)
        for column, name in month_label_columns(week_starts)
    ]
    days = [
        text_element(DAY_LABEL_RIGHT_EDGE_X, CELL_OFFSET + row * CELL_PITCH + DAY_LABEL_BASELINE_SHIFT, "end", name)
        for row, name in LABELED_WEEKDAY_ROWS.items()
    ]
    return "".join(months + days)


def widen_canvas(svg):
    match = VIEWBOX_PATTERN.search(svg)
    if match is None:
        raise ValueError("The snake SVG has no viewBox with width and height to widen.")
    x, y, width, height = (float(value) for value in match.groups())
    new_x, new_y = x - EXTRA_SPACE_LEFT, y - EXTRA_SPACE_TOP
    new_width, new_height = width + EXTRA_SPACE_LEFT, height + EXTRA_SPACE_TOP
    replacement = f'<svg viewBox="{new_x:g} {new_y:g} {new_width:g} {new_height:g}" width="{new_width:g}" height="{new_height:g}"'
    return svg[: match.start()] + replacement + svg[match.end():]


def label_css(theme):
    return f".lbl{{font:10px {LABEL_FONT};fill:{LABEL_COLORS[theme]}}}"


def decorate(svg, theme, today, glow):
    cells = read_grid_cells(svg)
    if not cells:
        raise ValueError("The snake SVG has no contribution cells to label.")
    styles = label_css(theme) + (GLOW_CSS if glow else "")
    decorated = widen_canvas(svg).replace("</style>", styles + "</style>", 1)
    return decorated.replace("</svg>", label_elements(week_start_of_each_column(cells, today)) + "</svg>", 1)


def parse_arguments():
    parser = argparse.ArgumentParser(description="Add month and weekday labels, and optional glow, to a Platane/snk SVG.")
    parser.add_argument("svg_path", type=Path)
    parser.add_argument("--theme", choices=sorted(LABEL_COLORS), required=True)
    parser.add_argument("--glow", action="store_true")
    parser.add_argument("--today", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    return parser.parse_args()


def main():
    arguments = parse_arguments()
    svg = arguments.svg_path.read_text(encoding="utf-8")
    decorated = decorate(svg, arguments.theme, arguments.today, arguments.glow)
    arguments.svg_path.write_text(decorated, encoding="utf-8")


if __name__ == "__main__":
    main()
