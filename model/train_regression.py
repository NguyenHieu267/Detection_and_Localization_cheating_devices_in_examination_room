"""Full retraining of three MLPs on one reproducible, group-disjoint split."""
import argparse
from datetime import datetime, timezone
import json
import re
from pathlib import Path

import joblib
import numpy as np
from sklearn.compose import TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupShuffleSplit
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from feature_extraction import feature_names, window_features
from prepare_dataset import ROOT, read_csv, write_csv


def sample_id(row):
    return json.dumps([row["dataset_id"], row["session"], row["run_id"], row["timestamp_ms"]])


def group_id(row, mode):
    if mode == "group_by_run":
        return json.dumps([row["dataset_id"], row["session"], row["run_id"]])
    if mode == "group_by_zone":
        return json.dumps([row["room_id"], row["Zone"]])
    if mode == "leave_one_room_out":
        return row["room_id"]
    raise ValueError("Unknown split mode")


def split_rows(rows, options):
    train_ratio, test_ratio = options["train_ratio"], options["test_ratio"]
    if not np.isclose(train_ratio + test_ratio, 1) or not 0 < test_ratio < 1:
        raise ValueError("Train/test ratios must be positive and sum to one")
    groups = np.array([group_id(row, options["mode"]) for row in rows])
    manifest_path = ROOT / options["manifest"]
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if manifest["options"] != options:
            raise ValueError("Split options changed. Use a new manifest path for a new experiment.")
        current = {sample_id(row): row for row in rows}
        for key, saved in manifest["test_samples"].items():
            if key not in current or current[key] != saved:
                raise ValueError("Frozen test sample changed/missing; do not silently replace the independent test")
        test_groups = set(manifest["test_groups"])
        test = np.array([i for i, group in enumerate(groups) if group in test_groups])
        train = np.array([i for i, group in enumerate(groups) if group not in test_groups])
    else:
        if options["mode"] == "leave_one_room_out":
            test = np.flatnonzero(groups == options["test_room"])
            train = np.flatnonzero(groups != options["test_room"])
        else:
            splitter = GroupShuffleSplit(n_splits=1, test_size=test_ratio,
                                         random_state=options["random_seed"])
            train, test = next(splitter.split(rows, groups=groups))
        manifest = {"options": options, "test_groups": sorted(set(groups[test])),
                    "test_samples": {sample_id(rows[i]): rows[i] for i in test}}
    if not len(train) or not len(test):
        raise ValueError("Split requires nonempty train and test groups")
    # New data from a frozen held-out group is also held out, never moved into training.
    manifest["test_samples"] = {sample_id(rows[i]): rows[i] for i in test}
    manifest["train_runs"] = sorted({group_id(rows[i], "group_by_run") for i in train})
    manifest["test_runs"] = sorted({group_id(rows[i], "group_by_run") for i in test})
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return train, test, manifest


def metrics(rows, prediction):
    actual = np.array([[float(row["true_x_m"]), float(row["true_y_m"])] for row in rows])
    errors = np.linalg.norm(prediction - actual, axis=1)
    inside = [(float(row["table_x_min_m"]) <= x <= float(row["table_x_max_m"]) and
               float(row["table_y_min_m"]) <= y <= float(row["table_y_max_m"]))
              for row, (x, y) in zip(rows, prediction)]
    return {"MDE_m": float(errors.mean()), "median_error_m": float(np.median(errors)),
            "RMSE_position_m": float(np.sqrt(np.mean(errors ** 2))),
            "p90_error_m": float(np.percentile(errors, 90)),
            "inside_table_pct": float(np.mean(inside) * 100)}


def train(config_path, prepared=None, output=None):
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    source = Path(prepared or ROOT / config["prepared_dir"])
    destination = Path(output or ROOT / config["output_dir"])
    tables = {size: list(read_csv(source / f"features_{size}.csv")) for size in (4, 8, 12)}
    rows = tables[12]
    if not rows:
        raise ValueError("No features. Run prepare_dataset.py and resolve Ground Truth issues first.")
    for size in (4, 8):
        if [sample_id(row) for row in tables[size]] != [sample_id(row) for row in rows]:
            raise ValueError("Feature files do not contain the same ordered samples")
    preparation = json.loads((source / "preparation_report.json").read_text(encoding="utf-8"))
    if preparation["config"] != config:
        raise ValueError("Dataset config changed after preprocessing; run prepare_dataset.py again")
    tr, te, manifest = split_rows(rows, config["split"])
    destination.mkdir(parents=True, exist_ok=True)
    previous = [int(match[1]) for path in destination.glob("model_v*")
                if (match := re.match(r"model_v(\d+)(?:_|\.)", path.name))]
    version = max(previous, default=0) + 1
    prefix = f"model_v{version}"
    experiment = config["experiment"]
    scores, bundles = [], {}
    y = np.array([[float(row["true_x_m"]), float(row["true_y_m"])] for row in rows])
    for size in (4, 8, 12):
        names = feature_names(size)
        x = np.array([[float(row[name]) if row[name] not in ("NULL", "") else np.nan
                       for name in names] for row in tables[size]])
        if not np.isfinite(x[tr]).any():
            raise ValueError("Training contains no observed RSSI")
        model = TransformedTargetRegressor(
            regressor=make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                                    StandardScaler(), MLPRegressor(
                                        hidden_layer_sizes=(64, 32), activation="relu", solver="adam",
                                        alpha=2, max_iter=450, random_state=config["split"]["random_seed"],
                                        early_stopping=False)),
            transformer=StandardScaler(),
        )
        model.fit(x[tr], y[tr])
        prediction = model.predict(x[te])
        score = {"features": size, "train_samples": len(tr), "test_samples": len(te),
                 **metrics([rows[i] for i in te], prediction)}
        scores.append(score)
        bundle = {"model": model, "model_type": "MLP", "feature_count": size,
                  "feature_names": names, "window_size": config["window_size"],
                  "room_width": experiment["room_width_m"], "room_length": experiment["room_length_m"],
                  "cell_width": experiment["cell_width_m"], "cell_length": experiment["cell_length_m"],
                  "grid_columns": round(experiment["room_width_m"] / experiment["cell_width_m"]),
                  "allowed_zones": sorted({row["Zone"] for row in rows}),
                  "ground_truth_mapping": list(read_csv(source / "ground_truth_mapping.csv")),
                  "config": config, "split": manifest, "metrics": score,
                  "preparation": preparation,
                  "created_utc": datetime.now(timezone.utc).isoformat(),
                  "label_semantics": "Excel geometric table center; phone position within table unknown"}
        bundles[size] = bundle
        joblib.dump(bundle, destination / f"{prefix}_features{size}.joblib", compress=3)
        write_csv(destination / f"{prefix}_predictions{size}.csv",
                  ["dataset_id", "run_id", "timestamp_ms", "true_x_m", "true_y_m", "pred_x_m", "pred_y_m"],
                  [{**rows[i], "pred_x_m": xy[0], "pred_y_m": xy[1]} for i, xy in zip(te, prediction)])
        print(json.dumps(score))
    best = min(scores, key=lambda score: score["MDE_m"])["features"]
    joblib.dump(bundles[best], destination / f"{prefix}.joblib", compress=3)
    summary = {"selected_features": best, "scores": scores, "split": manifest, "config": config,
               "caution": "Selection uses this held-out set. Confirm performance on another independent session; test rows were never used for fitting."}
    (destination / f"{prefix}_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_csv(destination / f"{prefix}_comparison.csv", list(scores[0]), scores)
    write_csv(destination / f"{prefix}_split.csv", ["sample_id", "dataset_id", "run_id", "partition"],
              [{"sample_id": sample_id(row), "dataset_id": row["dataset_id"],
                "run_id": row["run_id"], "partition": "test" if i in set(te) else "train"}
               for i, row in enumerate(rows)])
    training_report = {"train_samples": len(tr), "test_samples": len(te),
                       "train_runs": manifest["train_runs"], "test_runs": manifest["test_runs"],
                       "comparison": scores, "model": prefix}
    (source / "training_report.json").write_text(json.dumps(training_report, indent=2), encoding="utf-8")
    quality_rows = list(read_csv(source / "quality_report.csv"))
    for item in quality_rows:
        item["train_samples"] = sum(rows[i]["dataset_id"] == item["dataset_id"] for i in tr)
        item["test_samples"] = sum(rows[i]["dataset_id"] == item["dataset_id"] for i in te)
        for partition, indices in (("train", tr), ("test", te)):
            item[f"{partition}_runs"] = json.dumps(sorted({rows[i]["run_id"] for i in indices
                                                           if rows[i]["dataset_id"] == item["dataset_id"]}))
    if quality_rows:
        write_csv(source / "quality_report.csv", list(quality_rows[0]), quality_rows)
    print(f"Saved {destination / (prefix + '.joblib')}; change AI_MODEL_PATH explicitly to select it.")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(Path(__file__).with_name("datasets_config.json")))
    parser.add_argument("--prepared")
    parser.add_argument("--output")
    args = parser.parse_args()
    train(args.config, args.prepared, args.output)
