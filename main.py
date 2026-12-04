#!/usr/bin/env python3
"""Undervisited radar: rank low-visit games by breakout likelihood.

For every ``*.in`` file in $MAKEFUN_INPUT_DIR (JSON of the shape
``{"games": [...]}``, each game carrying ``id``, ``visits``,
``favorites``, ``avg_session_min``, ``days_since_release`` and a
``daily_visits`` window of ints), score how likely each game is to
break out to 100k visits within 30 days, keep only games still under
the 25k-visit radar, and write the most promising ids (at most 10,
best first) to ``<stem>.out`` in $MAKEFUN_OUTPUT_DIR as
``{"ranked": [...]}``.

Deterministic: Python stdlib only, no network, no randomness.
"""

import json
import math
import os

VISIT_CAP = 25000
MAX_RANKED = 10
NEW_GAME_BOOST = 5.0  # spec leaves the magnitude open; sized to lift genuine late-window launches over established slow growers


def breakout_score(game):
    daily = game["daily_visits"]
    visits = game["visits"]
    s7 = sum(daily[-7:])
    ratio_recent = (sum(daily[-3:]) + 1) / (sum(daily[-7:-3]) + 4)
    score = (
        1.2 * math.log(max(ratio_recent, 0.1))
        + 0.9 * math.log(s7 + 1)
        + 7 * game["favorites"] / (visits + 1)
        + 0.05 * game["avg_session_min"]
    )
    if is_new_game(daily):
        score += NEW_GAME_BOOST
    return score


def is_new_game(daily):
    midpoint = len(daily) // 2
    for index, visits in enumerate(daily):
        if visits != 0:
            return index >= midpoint
    return False  # all-zero window: no first-visit signal at all


def ranked_ids(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    candidates = [game for game in data["games"] if game["visits"] < VISIT_CAP]
    candidates.sort(key=breakout_score, reverse=True)
    return [game["id"] for game in candidates[:MAX_RANKED]]


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not input_dir or not output_dir:
        raise SystemExit("usage: MAKEFUN_INPUT_DIR=<dir> MAKEFUN_OUTPUT_DIR=<dir> python3 main.py")
    if not os.path.isdir(input_dir):
        raise SystemExit(f"MAKEFUN_INPUT_DIR does not exist: {input_dir}")
    os.makedirs(output_dir, exist_ok=True)
    for name in sorted(os.listdir(input_dir)):
        if not name.endswith(".in"):
            continue
        ranked = ranked_ids(os.path.join(input_dir, name))
        out_path = os.path.join(output_dir, name[:-3] + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ranked": ranked}) + "\n")


if __name__ == "__main__":
    main()
