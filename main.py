import json
import math
import os


def median(values):
    values = sorted(values)
    n = len(values)
    if n == 0:
        return None
    mid = n // 2
    if n % 2:
        return float(values[mid])
    return (values[mid - 1] + values[mid]) / 2.0


def game_score(game):
    dv = game["daily_visits"]
    recent7 = sum(dv[-7:])
    m3 = sum(dv[-3:]) / 3.0
    m4 = sum(dv[-7:-3]) / 4.0
    last5 = dv[-5:]
    nonzero = [v for v in last5 if v != 0]
    slope = nonzero[-1] / nonzero[0] if nonzero else 0.0
    return (
        0.48 * math.log(recent7 + 1)
        + 0.96 * math.log(max(m3 / (m4 + 1), 0.1))
        + 8.0 * game["favorites"] / (game["visits"] + 1)
        + 0.058 * game["avg_session_min"]
        + 0.18 * math.log(max(slope, 0.1))
    )


def main():
    in_dir = os.environ["MAKEFUN_INPUT_DIR"]
    out_dir = os.environ["MAKEFUN_OUTPUT_DIR"]
    os.makedirs(out_dir, exist_ok=True)

    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), encoding="utf-8") as fh:
            data = json.load(fh)

        ratios = []
        eligible = []
        for game in data.get("games", []):
            dv = game["daily_visits"]
            if game["visits"] >= 25000:
                ratios.append((sum(dv[-7:]) + 1.0) / (sum(dv[:7]) + 1.0))
            else:
                eligible.append(game)

        gate = median(ratios)
        ranked = []
        if gate is not None and gate >= 0.9:
            eligible.sort(key=lambda g: -game_score(g))
            ranked = [g["id"] for g in eligible[:10]]

        out_path = os.path.join(out_dir, name[:-3] + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump({"ranked": ranked}, fh, separators=(",", ":"))


if __name__ == "__main__":
    main()
