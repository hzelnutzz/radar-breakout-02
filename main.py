import json
import math
import os
from pathlib import Path
from statistics import median


def _first_nonzero(values):
    for value in values:
        if value:
            return value
    return 0


def _last_nonzero(values):
    for value in reversed(values):
        if value:
            return value
    return 0


def _drift_ratio(game):
    daily = game["daily_visits"]
    return (sum(daily[-7:]) + 1) / (sum(daily[:7]) + 1)


def _slope(game):
    window = game["daily_visits"][-5:]
    first = _first_nonzero(window)
    if not first:
        return 0.0
    return _last_nonzero(window) / first


def _score(game):
    daily = game["daily_visits"]
    recent = daily[-7:]
    m3 = sum(daily[-3:]) / 3.0
    m4 = sum(daily[-7:-3]) / 4.0
    return (
        0.48 * math.log(sum(recent) + 1)
        + 0.96 * math.log(max(m3 / (m4 + 1), 0.1))
        + 8.0 * game["favorites"] / (game["visits"] + 1)
        + 0.058 * game["avg_session_min"]
        + 0.18 * math.log(max(_slope(game), 0.1))
    )


def _rank(games):
    eligible = [game for game in games if game["visits"] < 25000]
    eligible.sort(key=_score, reverse=True)
    return [game["id"] for game in eligible[:10]]


def _process(input_path, output_path):
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    games = payload["games"]

    reference_ratios = [_drift_ratio(game) for game in games if game["visits"] >= 25000]
    ranked = []
    if not reference_ratios or median(reference_ratios) >= 0.9:
        ranked = _rank(games)

    output_path.write_text(
        json.dumps({"ranked": ranked}, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def main():
    input_dir = Path(os.environ["MAKEFUN_INPUT_DIR"])
    output_dir = Path(os.environ["MAKEFUN_OUTPUT_DIR"])
    output_dir.mkdir(parents=True, exist_ok=True)

    for input_path in sorted(input_dir.glob("*.in")):
        _process(input_path, output_dir / (input_path.stem + ".out"))


if __name__ == "__main__":
    main()
