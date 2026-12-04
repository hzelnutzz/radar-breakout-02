import json
import math
import os
import statistics
from pathlib import Path


def drift_ratio(game):
    d = game["daily_visits"]
    return (sum(d[-7:]) + 1) / (sum(d[:7]) + 1)


def tail_slope(d):
    tail = d[-5:]
    nonzero = [x for x in tail if x != 0]
    if not nonzero:
        return 0.0
    return nonzero[-1] / nonzero[0]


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


def process(in_path, out_dir):
    games = json.loads(in_path.read_text())["games"]
    refs = [drift_ratio(g) for g in games if g["visits"] >= 25000]
    gate = statistics.median(refs) if refs else 1.0

    ranked = []
    if gate >= 0.9:
        eligible = [g for g in games if g["visits"] < 25000]
        eligible.sort(key=lambda g: (-score_game(g), g["id"]))
        ranked = [g["id"] for g in eligible[:10]]

    (out_dir / (in_path.stem + ".out")).write_text(
        json.dumps({"ranked": ranked})
    )


def main():
    in_dir = Path(os.environ["MAKEFUN_INPUT_DIR"])
    out_dir = Path(os.environ["MAKEFUN_OUTPUT_DIR"])
    out_dir.mkdir(parents=True, exist_ok=True)
    for in_path in sorted(in_dir.glob("*.in")):
        process(in_path, out_dir)


if __name__ == "__main__":
    main()
