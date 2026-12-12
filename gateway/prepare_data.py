"""Clean the collected CSV files and export JSON for evaluation and the gateway.

Run from the project root:  .venv\\Scripts\\python.exe gateway\\prepare_data.py
Outputs in gateway/output/:
    frames.json              one record per frame of every kept run, with desk coordinates
    windows.json             non-overlapping 10 s windows: median per node per second, then mean
    fingerprint_<room>.json  desk positions and fingerprints (mean of all windows) for the gateway
Files in database/ are only read.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bayes import GROUNDTRUTH, NODES, ROOT, desk_positions, fingerprints

OUT = Path(__file__).with_name("output")
WINDOW_S = 10


def kept_runs(key, room):
    """run label -> start time (ms) of the Completed runs that are not excluded."""
    keep = {}
    for text in pd.read_csv(ROOT / room["runs_csv"])["details_json"]:
        run = json.loads(text)
        label = run["run_label"]
        if run["status"] != "Completed":
            print(f"  {key} {label}: removed, status {run['status']}")
        elif label in room["exclude"]:
            print(f"  {key} {label}: removed, listed in exclude")
        else:
            keep[label] = run["start_ms"]
    return keep


def room_frames(key, room):
    keep = kept_runs(key, room)
    desks = desk_positions(room)
    raw = pd.read_csv(ROOT / room["dataset_csv"], na_values=["NULL"])
    raw = raw[raw["Zone"].isin(keep)]
    ms = (pd.to_datetime(raw["timestamp"], utc=True) - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(milliseconds=1)
    zone = raw["Zone"].str.split("_").str[0]
    frames = pd.DataFrame({"dataset": key, "run": raw["Zone"], "zone": zone,
                           "t": (ms - raw["Zone"].map(keep)) / 1000})
    for node in NODES:
        frames[node] = raw[f"{node} - RSSI"]
    frames["x_m"] = zone.map(lambda z: desks[z][0])
    frames["y_m"] = zone.map(lambda z: desks[z][1])
    return frames


def room_windows(frames):
    """Median of each node in each second, then the mean of each 10 s block of a run."""
    seconds = frames.assign(second=(frames["t"] // 1).astype(int))
    seconds = seconds.groupby(["dataset", "run", "zone", "x_m", "y_m", "second"])[NODES].median().reset_index()
    seconds["window"] = seconds["second"] // WINDOW_S
    windows = seconds.groupby(["dataset", "run", "zone", "x_m", "y_m", "window"])[NODES].mean().reset_index()
    silent = windows[NODES].isna().any(axis=1)
    for _, w in windows[silent].iterrows():
        print(f"  {w['dataset']} {w['run']} window {w['window']}: removed, silent node")
    return windows[~silent]


def records(frame):
    """DataFrame -> list of dicts with NaN written as null."""
    return json.loads(frame.round(3).to_json(orient="records"))


def main():
    OUT.mkdir(exist_ok=True)
    all_frames, all_windows = [], []
    for key, room in GROUNDTRUTH["rooms"].items():
        print(f"{key}: {room['dataset_csv']}")
        frames = room_frames(key, room)
        windows = room_windows(frames)
        print(f"  {frames['run'].nunique()} runs, {len(frames)} frames, {len(windows)} windows")
        all_frames.append(frames)
        all_windows.append(windows)

        desks = desk_positions(room)
        zones, table = fingerprints(windows["zone"], windows[NODES].to_numpy())
        fingerprint = {"room": key, "nodes": GROUNDTRUTH["nodes"],
                       "desks": [{"zone": z, "x_m": desks[z][0], "y_m": desks[z][1],
                                  "fingerprint": [round(v, 2) for v in row]} for z, row in zip(zones, table)]}
        (OUT / f"fingerprint_{key}.json").write_text(json.dumps(fingerprint, indent=1), encoding="utf-8")

    (OUT / "frames.json").write_text(json.dumps(records(pd.concat(all_frames))), encoding="utf-8")
    (OUT / "windows.json").write_text(json.dumps(records(pd.concat(all_windows)), indent=0), encoding="utf-8")
    print(f"Written to {OUT}")


if __name__ == "__main__":
    main()
