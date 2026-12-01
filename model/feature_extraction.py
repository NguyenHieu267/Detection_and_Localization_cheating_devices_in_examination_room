"""Shared feature order for preprocessing, training and online prediction."""
import numpy as np

NODES = ["ESP01", "ESP02", "ESP03", "ESP04"]


def feature_names(size=12):
    names = [f"{node}_median" for node in NODES]
    if size >= 8:
        names += [f"{node}_std" for node in NODES]
    if size == 12:
        names += [f"{node}_observed_ratio" for node in NODES]
    if size not in (4, 8, 12):
        raise ValueError("Feature count must be 4, 8 or 12")
    return names


def window_features(rows, size=12):
    values = np.asarray(rows, dtype=float)
    medians, deviations = [], []
    for column in values.T:
        observed = column[np.isfinite(column)]
        medians.append(float(np.median(observed)) if len(observed) else np.nan)
        deviations.append(float(np.std(observed, ddof=0)) if len(observed) else np.nan)
    features = medians
    if size >= 8:
        features += deviations
    if size == 12:
        features += np.isfinite(values).mean(axis=0).tolist()
    return np.asarray(features, dtype=float)
