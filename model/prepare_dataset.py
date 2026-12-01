"""Prepare labelled vectors/features separately from original raw collection files."""
import argparse
import csv
import hashlib
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import re
import statistics

from openpyxl import load_workbook
from feature_extraction import NODES, feature_names, window_features

ROOT = Path(__file__).resolve().parent.parent
GT_FIELDS = ["dataset_id", "room_id", "Zone", "grid_row_start", "grid_row_end",
             "grid_col_start", "grid_col_end", "true_x_m", "true_y_m", "table_center_x_m",
             "table_center_y_m", "table_width_m", "table_length_m", "table_x_min_m",
             "table_x_max_m", "table_y_min_m", "table_y_max_m", "orientation", "excel_range"]
META = ["dataset_id", "room_id", "session", "run_id", "Zone", "timestamp_ms",
        "true_x_m", "true_y_m", "table_x_min_m", "table_x_max_m", "table_y_min_m", "table_y_max_m"]
RSSI = [f"{node} - RSSI" for node in NODES]
VECTOR_FIELDS = META + RSSI + ["Vector RSSI"]


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        reader.fieldnames = [name.replace("`", "").strip() for name in reader.fieldnames]
        yield from reader


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "NULL" if value is None else value for key, value in row.items()})


def timestamp_ms(value):
    text = str(value).strip().strip("`")
    if "T" in text:
        date = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if date.utcoffset() is None:
            raise ValueError("Timestamp has no timezone")
        delta = date - datetime(1970, 1, 1, tzinfo=timezone.utc)
        return delta.days * 86400000 + delta.seconds * 1000 + delta.microseconds // 1000
    if "e" in text.lower():
        raise ValueError("Rounded/scientific timestamp cannot establish original milliseconds")
    number = Decimal(text)
    if number != int(number):
        raise ValueError("Timestamp must be integer milliseconds")
    return int(number)


def ground_truth(dataset, experiment):
    book = load_workbook(ROOT / dataset["ground_truth"], data_only=True)
    sheet = book[dataset["sheet"]] if dataset.get("sheet") else book.active
    zones, problems = {}, []
    for row in sheet.iter_rows(min_row=2, max_row=16, min_col=3, max_col=17):
        for cell in row:
            label = str(cell.value or "").strip().upper()
            if not re.fullmatch(r"Z(?:[1-9]|1[0-9]|2[0-5])", label):
                continue
            merged = next((region for region in sheet.merged_cells.ranges
                           if cell.coordinate in region), None)
            bounds = (merged.min_col, merged.min_row, merged.max_col, merged.max_row) if merged else (
                cell.column, cell.row, cell.column, cell.row)
            c1, r1, c2, r2 = bounds
            if not (3 <= c1 <= c2 <= 17 and 2 <= r1 <= r2 <= 16):
                problems.append(f"{label}: merged region crosses C2:Q16")
                continue
            zones.setdefault(label, []).append((c1 - 2, r1 - 1, c2 - 2, r2 - 1,
                                               str(merged) if merged else cell.coordinate))
    result = {}
    for label, regions in zones.items():
        # Repeated adjacent labels can describe the same marked region; disjoint labels are ambiguous.
        cells = {(c, r) for c1, r1, c2, r2, _ in regions
                 for c in range(c1, c2 + 1) for r in range(r1, r2 + 1)}
        c1, c2 = min(c for c, r in cells), max(c for c, r in cells)
        r1, r2 = min(r for c, r in cells), max(r for c, r in cells)
        if len(cells) != (c2 - c1 + 1) * (r2 - r1 + 1):
            problems.append(f"{label}: disjoint/ambiguous markings")
            continue
        cw, ch = experiment["cell_width_m"], experiment["cell_length_m"]
        x, y = (c1 + c2 - 1) * cw / 2, (r1 + r2 - 1) * ch / 2
        orientation = dataset.get("zone_orientations", {}).get(label)
        if orientation is None:
            orientation = "vertical" if r2 - r1 > c2 - c1 else dataset.get("default_orientation", "horizontal")
        if orientation not in ("horizontal", "vertical"):
            problems.append(f"{label}: unknown table orientation")
            continue
        width, length = ((1.2, 0.6) if orientation == "horizontal" else (0.6, 1.2))
        if not (0 <= x <= experiment["room_width_m"] and 0 <= y <= experiment["room_length_m"]):
            problems.append(f"{label}: center outside room")
            continue
        if (x - width / 2 < 0 or y - length / 2 < 0 or
                x + width / 2 > experiment["room_width_m"] or
                y + length / 2 > experiment["room_length_m"]):
            problems.append(f"{label}: table region extends beyond room; verify orientation/Excel")
        result[label] = dict(zip(GT_FIELDS, [
            dataset["dataset_id"], dataset["room_id"], label, r1, r2, c1, c2,
            x, y, x, y, width, length, x - width / 2, x + width / 2,
            y - length / 2, y + length / 2, orientation, ";".join(region[4] for region in regions),
        ]))
    book.close()
    return result, problems


def prepare(config_path, output=None):
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    destination = Path(output or ROOT / config.get("prepared_dir", "model/prepared"))
    vectors, mappings, features = [], [], {size: [] for size in (4, 8, 12)}
    reports, excluded = [], []
    for dataset in config["datasets"]:
        if not dataset.get("enabled", True):
            continue
        report = {"dataset_id": dataset["dataset_id"], "room_id": dataset["room_id"], "issues": []}
        missing = [dataset[key] for key in ("raw", "runs", "ground_truth")
                   if not (ROOT / dataset[key]).is_file()]
        runs = {}
        if (ROOT / dataset["runs"]).exists():
            for row in read_csv(ROOT / dataset["runs"]):
                run = json.loads(row["details_json"])
                key = (run["session"], run["run_label"])
                if key in runs:
                    raise ValueError(f"Duplicate run in {dataset['dataset_id']}: {key}")
                runs[key] = run
        report.update(runs=len(runs), completed=sum(r["status"] == "Completed" for r in runs.values()),
                      partial=sum(r["status"] == "Partial" for r in runs.values()))
        report["recorded_run_geometry"] = {run["measurement_id"]: run.get("room", {})
                                           for run in runs.values()}
        report["input_sha256"] = {key: hashlib.sha256((ROOT / dataset[key]).read_bytes()).hexdigest()
                                  for key in ("raw", "runs", "ground_truth")
                                  if (ROOT / dataset[key]).is_file()}
        mapping, issues = ground_truth(dataset, config["experiment"]) if not missing else ({}, [])
        mappings.extend(mapping.values())
        report["issues"] += issues
        report.update(missing_files=missing, valid_gt_zones=len(mapping),
                      missing_gt_zones=sorted({r["zone"] for r in runs.values()} - mapping.keys()))
        buckets, accepted, raw_total, invalid = {}, {}, 0, 0
        for key, run in runs.items():
            reason = next((bad["reason"] for bad in config.get("excluded_runs", [])
                           if bad["dataset_id"] == dataset["dataset_id"] and bad["run_label"] == run["run_label"]), None)
            if reason is None and config.get("exclude_partial", True) and run["status"] == "Partial":
                reason = "Partial"
            if reason is None and run["zone"] not in mapping:
                reason = "Missing/ambiguous Excel Ground Truth"
            if reason:
                excluded.append({"dataset_id": dataset["dataset_id"], "session": key[0],
                                 "run_label": key[1], "reason": reason})
            else:
                accepted[key] = run
        if (ROOT / dataset["raw"]).exists():
            for row in read_csv(ROOT / dataset["raw"]):
                raw_total += 1
                key = (row["session"].strip(), row["Zone"].strip())
                run = accepted.get(key)
                if run is None:
                    continue
                try:
                    stamp = timestamp_ms(row["timestamp"])
                    if not run["start_ms"] <= stamp < run["end_ms"]:
                        invalid += 1
                        continue
                    second = stamp // 1000 * 1000
                    node_values = buckets.setdefault((key, second), [[] for _ in NODES])
                    for index, column in enumerate(RSSI):
                        value = row[column].strip()
                        if value.lower() not in ("", "null", "nan", "na"):
                            rssi = float(value)
                            if not -127 <= rssi <= 0:
                                raise ValueError("RSSI outside range")
                            node_values[index].append(rssi)
                except (ValueError, KeyError):
                    invalid += 1
        dataset_vectors = []
        for key, run in accepted.items():
            gt = mapping[run["zone"]]
            run_rows = []
            for stamp in range(run["start_ms"] // 1000 * 1000, run["end_ms"], 1000):
                values = buckets.get((key, stamp), [[] for _ in NODES])
                vector = [statistics.median(node) if node else None for node in values]
                meta = {"dataset_id": dataset["dataset_id"], "room_id": dataset["room_id"],
                        "session": key[0], "run_id": run["measurement_id"], "Zone": run["zone"],
                        "timestamp_ms": stamp, **{field: gt[field] for field in META if field in gt}}
                item = {**meta, **dict(zip(RSSI, vector)), "Vector RSSI": json.dumps(vector)}
                run_rows.append(item)
            dataset_vectors.extend(run_rows)
            size = config.get("window_size", 10)
            # A 30 s run may intersect 31 Unix buckets. Never produce more than floor(duration/10) windows.
            limit = min(len(run_rows) // size, (run["end_ms"] - run["start_ms"]) // (size * 1000))
            for block in range(limit):
                window = run_rows[block * size:(block + 1) * size]
                data = [[row[column] for column in RSSI] for row in window]
                for count in features:
                    values = window_features(data, count)
                    features[count].append({**{k: window[0][k] for k in META},
                                            **dict(zip(feature_names(count), values))})
        vectors.extend(dataset_vectors)
        report.update(raw_rows=raw_total, zones=len({r["zone"] for r in runs.values()}),
                      accepted_runs=len(accepted), invalid_rows=invalid, vectors=len(dataset_vectors),
                      missing_ratio={column: sum(r[column] is None for r in dataset_vectors) / len(dataset_vectors)
                                     if dataset_vectors else None for column in RSSI})
        report["feature_samples"] = sum(row["dataset_id"] == dataset["dataset_id"]
                                        for row in features[12])
        if not dataset.get("positions_confirmed", False):
            report["issues"].append("ESP positions in config are provisional; confirm physical installation. Legacy runs retain their original snapshots.")
        reports.append(report)
    write_csv(destination / "ground_truth_mapping.csv", GT_FIELDS, mappings)
    write_csv(destination / "dataset_vectors.csv", VECTOR_FIELDS, vectors)
    for count, rows in features.items():
        write_csv(destination / f"features_{count}.csv", META + feature_names(count), rows)
    write_csv(destination / "excluded_runs.csv", ["dataset_id", "session", "run_label", "reason"], excluded)
    write_csv(destination / "quality_report.csv", ["dataset_id", "room_id", "runs", "completed", "partial",
              "raw_rows", "zones", "accepted_runs", "invalid_rows", "vectors", "valid_gt_zones",
              "missing_gt_zones", "missing_files", "missing_ratio", "feature_samples", "issues"], reports)
    summary = {"datasets": reports, "excluded_runs": excluded,
               "feature_counts": {str(size): len(rows) for size, rows in features.items()},
               "config": config, "point_label": "geometric table center, not measured phone position"}
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "preparation_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({"feature_counts": summary["feature_counts"], "datasets": reports}, indent=2))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(Path(__file__).with_name("datasets_config.json")))
    parser.add_argument("--output")
    args = parser.parse_args()
    prepare(args.config, args.output)
