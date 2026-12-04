"""Bayes fingerprint localization of examination desks from the gateway CSV files.

Input : the raw dataset written by the gateway in collection mode (one row per frame)
        and its *_runs.csv file, plus the measured desk coordinates of the room.
Output: for every 10 s test window, the estimated position (x, y), the nearest desk
        and the error; a summary per test type.

Formula (RADAR + Roos et al. 2002 + Horus):
    D2_c = sum_i (r_i - F_c,i)^2                       distance to the fingerprint of desk c
    w_c  = exp(-D2_c / (2 sigma^2)) / sum_k exp(-D2_k / (2 sigma^2))
    (x, y) = sum_c w_c (x_c, y_c)

Steps:
    1. frames -> median RSSI per node per second
    2. 10 consecutive seconds -> mean per node = vector r (windows with a silent node are skipped)
    3. fingerprint F_c = mean of the windows in the first half of the first run of desk c
    4. test: second half of the first run ("same") and every later run ("later")
The true desk position is used only to compute the error, never in the estimate.
"""
import argparse
import json

import numpy as np
import pandas as pd

NODES = ["ESP01", "ESP02", "ESP03", "ESP04"]


def desk_positions(room):
    """Desk number -> (x, y) in metres from ESP01. Desks are numbered column by column
    in a snake: Z1 next to ESP01, up the first column, down the second, ..."""
    positions, desk = {}, 1
    for col, x in enumerate(room["xs"]):
        ys = room["ys"] if col % 2 == 0 else room["ys"][::-1]
        for y in ys:
            positions[desk] = (x, y)
            desk += 1
    return positions


def completed_runs(runs_csv, exclude):
    runs = [json.loads(text) for text in pd.read_csv(runs_csv)["details_json"]]
    return {run["run_label"] for run in runs
            if run["status"] == "Completed" and run["run_label"] not in exclude}


def seconds_table(dataset_csv, labels):
    """Median RSSI of each node in each second of each run."""
    raw = pd.read_csv(dataset_csv, na_values=["NULL"])
    raw = raw[raw["Zone"].isin(labels)]
    ms = (pd.to_datetime(raw["timestamp"], utc=True) - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(milliseconds=1)
    raw = raw.assign(second=ms // 1000)
    long = raw.melt(id_vars=["Zone", "second"], value_vars=[f"{n} - RSSI" for n in NODES],
                    var_name="node", value_name="rssi").dropna()
    long["node"] = long["node"].str[:5]
    table = long.groupby(["Zone", "second", "node"])["rssi"].median().unstack("node")
    return table[NODES]


def windows(seconds, k):
    """All k-second windows of a run without a silent node, as the mean per node."""
    out = []
    for start in range(len(seconds) - k + 1):
        w = seconds.iloc[start:start + k]
        if not w.isna().any().any():
            out.append(w.mean().to_numpy())
    return out


def split(table, k):
    """Map windows (first half of the first run of each desk) and test windows."""
    map_w, test_w = {}, []
    first_run = {}
    for label in sorted(table.index.get_level_values(0).unique(),
                        key=lambda s: (int(s.split("_")[0][1:]), int(s.split("run")[1]))):
        desk = int(label.split("_")[0][1:])
        seconds = table.loc[label].sort_index()
        half = len(seconds) // 2
        if desk not in first_run:
            first_run[desk] = label
            map_w.setdefault(desk, []).extend(windows(seconds.iloc[:half], k))
            test_w += [(desk, label, "same", r) for r in windows(seconds.iloc[half:], k)]
        else:
            test_w += [(desk, label, "later", r) for r in windows(seconds, k)]
    return map_w, test_w


def bayes_position(r, fingerprints, xy, sigma):
    d2 = ((r[None, :] - fingerprints) ** 2).sum(axis=1)
    loglik = -d2 / (2 * sigma ** 2)
    w = np.exp(loglik - loglik.max())          # subtracting the max does not change w after normalising
    w /= w.sum()
    return w @ xy, d2, w


def wcl_position(r, room):
    """Weighted centroid baseline: nodes at the room corners, w_i = 10^((r_i - max r) / 10)."""
    corners = np.array([[0, 0], [room["width_m"], 0], [0, room["length_m"]], [room["width_m"], room["length_m"]]])
    w = 10 ** ((r - r.max()) / 10)
    return w @ corners / w.sum()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rooms", default="localization/rooms.json")
    parser.add_argument("--room", required=True, help="key in rooms.json, e.g. 401c4_02")
    parser.add_argument("--sigma", type=float, default=1.5, help="RSSI standard deviation in dB")
    parser.add_argument("--window", type=int, default=10, help="window length in seconds")
    parser.add_argument("--sweep", nargs="*", type=float, metavar="SIGMA",
                        help="also print the same-run error for these sigma values, e.g. --sweep 0.5 1 1.5 2 3")
    parser.add_argument("--out", help="optional CSV with one row per test window")
    args = parser.parse_args()

    room = json.load(open(args.rooms, encoding="utf-8"))[args.room]
    desks = desk_positions(room)
    labels = completed_runs(room["runs_csv"], set(room.get("exclude", [])))
    table = seconds_table(room["dataset_csv"], labels)
    map_w, test_w = split(table, args.window)

    desk_ids = sorted(map_w)
    fingerprints = np.array([np.mean(map_w[d], axis=0) for d in desk_ids])
    xy = np.array([desks[d] for d in desk_ids])

    rows = []
    for desk, label, part, r in test_w:
        (x, y), _, _ = bayes_position(r, fingerprints, xy, args.sigma)
        nearest = min(desks, key=lambda d: (desks[d][0] - x) ** 2 + (desks[d][1] - y) ** 2)
        tx, ty = desks[desk]
        wx, wy = wcl_position(r, room)
        rows.append({"run": label, "test": part, "true_desk": desk, "x_m": round(x, 3), "y_m": round(y, 3),
                     "est_desk": nearest, "error_m": round(float(np.hypot(x - tx, y - ty)), 3),
                     "correct": nearest == desk, "wcl_error_m": round(float(np.hypot(wx - tx, wy - ty)), 3),
                     **{f"r_{n}": round(v, 2) for n, v in zip(NODES, r)}})
    result = pd.DataFrame(rows)

    print(f"Room {args.room}: {len(labels)} completed runs, {len(desk_ids)} desks in the map, "
          f"sigma = {args.sigma} dB, window = {args.window} s")
    for part, g in result.groupby("test", sort=False):
        print(f"  {part:5s}: {len(g):4d} windows, mean error {g.error_m.mean():.2f} m, "
              f"correct desk {100 * g.correct.mean():.0f} %  (WCL on the same windows: {g.wcl_error_m.mean():.2f} m)")
    later = result[result.test == "later"]
    for label, g in later.groupby("run"):
        print(f"    {label}: mean error {g.error_m.mean():.2f} m, correct desk {100 * g.correct.mean():.0f} %")
    same = [(desk, r) for desk, _, part, r in test_w if part == "same"]
    for sigma in args.sweep or []:
        errors, hits = [], []
        for desk, r in same:
            (x, y), _, _ = bayes_position(r, fingerprints, xy, sigma)
            nearest = min(desks, key=lambda d: (desks[d][0] - x) ** 2 + (desks[d][1] - y) ** 2)
            errors.append(np.hypot(x - desks[desk][0], y - desks[desk][1]))
            hits.append(nearest == desk)
        print(f"  sigma {sigma:4.2f} dB: same-run mean error {np.mean(errors):.2f} m, correct desk {100 * np.mean(hits):.0f} %")
    if args.out:
        result.to_csv(args.out, index=False)


if __name__ == "__main__":
    main()
