#!/usr/bin/env python3
"""Undervisited radar ranking.

Reads game snapshots (*.in) from $MAKEFUN_INPUT_DIR and writes one ranking
file (<input stem>.out) into $MAKEFUN_OUTPUT_DIR for each snapshot. A ranking
holds at most 10 string ids of under-visited games, likeliest breakout first.

Python 3 stdlib only; deterministic; no network access. The scoring weights,
the gate threshold, and the window constants are fixed by the task spec.
"""

import json
import math
import os
import statistics

BIG_VISIT_THRESHOLD = 25000
GATE_MEDIAN_FLOOR = 0.93
GATE_FIRST7_MIN_VISITS = 400
MAX_RANKED = 10


def drift_ratio(game):
    """Latest-7-days vs first-7-days visit drift, +1 smoothed; the gate metric."""
    daily = game["daily_visits"]
    return (sum(daily[-7:]) + 1) / (sum(daily[:7]) + 1)


def first_nonzero_position(daily):
    """Index of the first nonzero entry of daily_visits; 14 when all are zero."""
    for index, visits in enumerate(daily):
        if visits != 0:
            return index
    return 14


def breakout_score(game):
    """Likeliest-breakout score; higher means a likelier breakout."""
    daily = game["daily_visits"]
    s7 = sum(daily[-7:])
    r3 = (sum(daily[-3:]) + 1) / (sum(daily[-7:-3]) + 4)
    r7 = (s7 + 1) / (sum(daily[:7]) + 1)
    fav_ratio = game["favorites"] / (game["visits"] + 1)
    first_pos = first_nonzero_position(daily)
    return (
        2.508 * math.log(max(r3, 0.1))
        + 1.104 * math.log(max(r7, 0.1))
        - 0.394 * math.log(s7 + 1)
        + 2.0 * 100 * fav_ratio
        + 0.59 * game["avg_session_min"]
        - 0.080 * game["days_since_release"] / 30
        - 0.499 * first_pos / 14
    )


def rank_games(games):
    """Rank the under-visited games of one snapshot, honoring the drift gate."""
    big = [
        game
        for game in games
        if game["visits"] >= BIG_VISIT_THRESHOLD
        and sum(game["daily_visits"][:7]) >= GATE_FIRST7_MIN_VISITS
    ]
    if big and statistics.median(drift_ratio(game) for game in big) < GATE_MEDIAN_FLOOR:
        return []
    eligible = [game for game in games if game["visits"] < BIG_VISIT_THRESHOLD]
    scored = sorted(
        ((breakout_score(game), str(game["id"])) for game in eligible),
        key=lambda item: (-item[0], item[1]),
    )
    return [game_id for _, game_id in scored[:MAX_RANKED]]


def main():
    input_dir = os.environ["MAKEFUN_INPUT_DIR"]
    output_dir = os.environ["MAKEFUN_OUTPUT_DIR"]
    os.makedirs(output_dir, exist_ok=True)
    for name in sorted(os.listdir(input_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(input_dir, name), encoding="utf-8") as source:
            snapshot = json.load(source)
        ranked = rank_games(snapshot["games"])
        out_name = name[: -len(".in")] + ".out"
        with open(os.path.join(output_dir, out_name), "w", encoding="utf-8") as target:
            json.dump({"ranked": ranked}, target, separators=(",", ":"))


if __name__ == "__main__":
    main()
