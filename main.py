#!/usr/bin/env python3
"""Undervisited radar ranking (v3).

The radar reads a snapshot of platform games and surfaces the under-visited
ones that look most likely to break out next, likeliest breakout first.

One snapshot is processed in three steps:

1. Drift gate. Big games (visits >= 25000) never enter the ranking, but
   they vote on platform health: when the median of their
   latest-week/first-week visit drift ratio falls below 0.90, the snapshot
   is treated as cooling and the radar reports nothing.
2. Scoring. Every remaining under-visited game gets a breakout score that
   blends late-window visit acceleration (smoothed log ratios), favorite
   rate, average session length, release recency, and how early in the
   window the game first saw traffic.
3. Ranking. The top 10 ids by score, ties broken by id for determinism.

``daily_visits`` windows may hold 7 or 14 entries, so every window slice is
taken relative to the end of the list (``d[-7:]``, ``d[:7]``, ``d[-7:-3]``,
``d[-3:]``), while the first-traffic sentinel and its divisor stay pinned
at 14 exactly as the task spec fixes them.

Python 3 stdlib only; deterministic; no network access.
"""

import json
import math
import os
import statistics

BIG_GAME_MIN_VISITS = 25000
DRIFT_GATE_FLOOR = 0.90
RANKED_LIMIT = 10
# Spec-pinned regardless of how long the daily_visits window happens to be:
# both the first-traffic sentinel below and the 0.5*x/14 divisor are 14.
FIRST_TRAFFIC_SENTINEL = 14


def drift_ratio(daily_visits):
    """Latest-week vs first-week visit drift for one game (+1 smoothed).

    A value below 1.0 means the game's newest week is quieter than its
    first week; the drift gate takes the median of this ratio over the
    snapshot's big games.
    """
    return (sum(daily_visits[-7:]) + 1) / (sum(daily_visits[:7]) + 1)


def first_traffic_day(daily_visits):
    """Index of the first nonzero entry of daily_visits; 14 when all zero."""
    for index, visits in enumerate(daily_visits):
        if visits != 0:
            return index
    return FIRST_TRAFFIC_SENTINEL


def breakout_score(game):
    """Breakout likelihood of one under-visited game; higher ranks first.

    ``r3`` lifts the newest three days over the four days before them and
    ``r7`` lifts the latest week over the first week; both are smoothed
    visit ratios whose logs reward late acceleration.
    """
    daily_visits = game["daily_visits"]
    latest_week = sum(daily_visits[-7:])
    r3 = (sum(daily_visits[-3:]) + 1) / (sum(daily_visits[-7:-3]) + 4)
    r7 = (latest_week + 1) / (sum(daily_visits[:7]) + 1)
    favorite_rate = game["favorites"] / (game["visits"] + 1)
    first_pos = first_traffic_day(daily_visits)
    return (
        2.6 * math.log(max(r3, 0.1))
        + 1.1 * math.log(max(r7, 0.1))
        - 0.4 * math.log(latest_week + 1)
        + 167.0 * favorite_rate
        + 0.59 * game["avg_session_min"]
        - 0.09 * game["days_since_release"] / 30
        - 0.5 * first_pos / 14
    )


def gate_is_closed(games):
    """True when the big-game drift median signals a cooling platform.

    A snapshot without big games has nothing to gate on, so the gate stays
    open in that case.
    """
    big_games = [game for game in games if game["visits"] >= BIG_GAME_MIN_VISITS]
    if not big_games:
        return False
    ratios = [drift_ratio(game["daily_visits"]) for game in big_games]
    return statistics.median(ratios) < DRIFT_GATE_FLOOR


def rank_snapshot(games):
    """Rank one snapshot: up to 10 under-visited ids, likeliest breakout first.

    Big games only take part in the drift gate, never in the ranking
    itself, and a closed gate yields an empty ranking rather than a
    partial one.
    """
    if gate_is_closed(games):
        return []
    under_visited = [game for game in games if game["visits"] < BIG_GAME_MIN_VISITS]
    scored = sorted(
        ((breakout_score(game), str(game["id"])) for game in under_visited),
        key=lambda item: (-item[0], item[1]),
    )
    return [game_id for _, game_id in scored[:RANKED_LIMIT]]


def main():
    input_dir = os.environ["MAKEFUN_INPUT_DIR"]
    output_dir = os.environ["MAKEFUN_OUTPUT_DIR"]
    os.makedirs(output_dir, exist_ok=True)
    for name in sorted(os.listdir(input_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(input_dir, name), encoding="utf-8") as source:
            snapshot = json.load(source)
        ranked = rank_snapshot(snapshot["games"])
        output_path = os.path.join(output_dir, name[: -len(".in")] + ".out")
        with open(output_path, "w", encoding="utf-8") as target:
            json.dump({"ranked": ranked}, target, separators=(",", ":"))


if __name__ == "__main__":
    main()
