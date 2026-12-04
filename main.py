import json
import math
import os
import statistics


def _score(game):
    d = game["daily_visits"]

    m3 = sum(d[-3:]) / 3.0
    m4 = sum(d[-7:-3]) / 4.0

    tail = d[-5:]
    nonzero = [x for x in tail if x != 0]
    # A slope needs two distinct nonzero observations and a nonzero denominator;
    # otherwise use a neutral value so sparse tails are not penalized.
    if len(nonzero) >= 2 and nonzero[0] != 0:
        slope = nonzero[-1] / nonzero[0]
    else:
        slope = 1.0

    return (
        0.48 * math.log(sum(d[-7:]) + 1)
        + 0.96 * math.log(max(m3 / (m4 + 1), 0.1))
        + 8.0 * game["favorites"] / (game["visits"] + 1)
        + 0.058 * game["avg_session_min"]
        + 0.18 * math.log(max(slope, 0.1))
    )


def main():
    input_dir = os.environ["MAKEFUN_INPUT_DIR"]
    output_dir = os.environ["MAKEFUN_OUTPUT_DIR"]
    os.makedirs(output_dir, exist_ok=True)

    for name in sorted(os.listdir(input_dir)):
        if not name.endswith(".in"):
            continue

        with open(os.path.join(input_dir, name), encoding="utf-8") as f:
            games = json.load(f)["games"]

        drifts = [
            (sum(g["daily_visits"][-7:]) + 1) / (sum(g["daily_visits"][:7]) + 1)
            for g in games
            if g["visits"] >= 25000
        ]
        # No high-visit reference games means no drift signal, so allow scoring.
        drift_median = statistics.median_low(drifts) if drifts else 1.0

        if drift_median < 0.9:
            ranked = []
        else:
            eligible = [g for g in games if g["visits"] < 25000]
            ranked = [g["id"] for g in sorted(eligible, key=_score, reverse=True)[:10]]

        with open(os.path.join(output_dir, name[:-3] + ".out"), "w", encoding="utf-8") as f:
            json.dump({"ranked": ranked}, f)
            f.write("\n")


if __name__ == "__main__":
    main()
