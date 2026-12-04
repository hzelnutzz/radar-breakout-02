"""Undervisited Radar engine.

Reads JSON game records from every *.in file in MAKEFUN_INPUT_DIR, applies a
drift gate using high-visit reference games, ranks eligible low-visit games by
a likelihood score, and writes MAKEFUN_OUTPUT_DIR/<stem>.out for each input.
"""

import json
import math
import os
from pathlib import Path
import statistics


def tail_slope(daily_visits):
    """Compute recent-traffic slope from the last five daily visits.

    The slope is the last (rightmost) nonzero value divided by the first
    (leftmost) nonzero value in the tail. It returns 0.0 when the tail is
    entirely zero, and 1.0 when only one value is nonzero.
    """
    tail = daily_visits[-5:]
    first = next((x for x in tail if x != 0), None)
    if first is None:
        return 0.0
    last = next(x for x in reversed(tail) if x != 0)
    return last / first


def score_game(game):
    d = game["daily_visits"]
    m3 = sum(d[-3:]) / 3.0
    m4 = sum(d[-7:-3]) / 4.0
    slope = tail_slope(d)
    return (
        0.48 * math.log(sum(d[-7:]) + 1)
        + 0.96 * math.log(max(m3 / (m4 + 1), 0.1))
        + 8.0 * game["favorites"] / (game["visits"] + 1)
        + 0.058 * game["avg_session_min"]
        + 0.18 * math.log(max(slope, 0.1))
    )


def drift_ratio(game):
    d = game["daily_visits"]
    return (sum(d[-7:]) + 1) / (sum(d[:7]) + 1)


def process_file(path, out_dir):
    games = json.loads(path.read_text())["games"]
    refs = [drift_ratio(g) for g in games if g["visits"] >= 25000]
    median = statistics.median(refs) if refs else 1.0
    if median < 0.9:
        ranked = []
    else:
        eligible = [g for g in games if g["visits"] < 25000]
        eligible.sort(key=lambda g: (-score_game(g), g["id"]))
        ranked = [g["id"] for g in eligible[:10]]
    (out_dir / (path.stem + ".out")).write_text(json.dumps({"ranked": ranked}))


def main():
    in_dir = Path(os.environ["MAKEFUN_INPUT_DIR"])
    out_dir = Path(os.environ["MAKEFUN_OUTPUT_DIR"])
    out_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(in_dir.glob("*.in")):
        process_file(path, out_dir)


if __name__ == "__main__":
    main()
# reviewed by agent
