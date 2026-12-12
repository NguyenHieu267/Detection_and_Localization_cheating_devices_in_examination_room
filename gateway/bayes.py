"""Bayes fingerprint localization of exam desks and the room ground truth.

    D2_c = sum_i (r_i - F_c,i)^2                       distance to the fingerprint of desk c
    P(c | r) = exp(-D2_c / 2 sigma^2) / sum_k exp(-D2_k / 2 sigma^2)

Sources: RADAR (Bahl & Padmanabhan, INFOCOM 2000), Roos et al. (IJWIN 2002), Horus (MobiSys 2005).
Only nodes with data enter D2, so a silent node does not stop localization.
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
GROUNDTRUTH = json.loads(Path(__file__).with_name("groundtruth.json").read_text(encoding="utf-8"))
NODES = ["ESP01", "ESP02", "ESP03", "ESP04"]


def desk_cells(room):
    """Zone -> (first, last column, first, last row) of the grid cells the desk covers, from 1.

    Z1 is the bottom-right desk and numbering snakes column by column from the right:
    Z1-Z5 up, Z6-Z10 down, ..., Z25 top-left. An override replaces the rows of a desk.
    """
    cells = {}
    for i, cols in enumerate(reversed(room["cols"])):
        for rows in room["rows"][::-1] if i % 2 == 0 else room["rows"]:
            zone = f"Z{len(cells) + 1}"
            cells[zone] = (*cols, *room["override"].get(zone, rows))
    return cells


def desk_positions(room):
    """Zone -> desk centre (x, y) in metres: the mean of its cell centres, (k - 0.5) * cell."""
    centre = lambda a, b: round(((a + b) / 2 - 0.5) * GROUNDTRUTH["cell_m"], 3)
    return {zone: (centre(c0, c1), centre(r0, r1)) for zone, (c0, c1, r0, r1) in desk_cells(room).items()}


def fingerprints(zones, vectors):
    """Mean RSSI vector of each zone: (sorted zone names, zones x nodes matrix)."""
    zones = np.asarray(zones)
    names = sorted(set(zones), key=lambda z: int(z[1:]))
    return names, np.array([np.nanmean(vectors[zones == z], axis=0) for z in names])


def probabilities(r, table, sigma):
    """P(desk | r) for every row of the fingerprint table; NaN in r marks a silent node."""
    used = ~np.isnan(r)
    d2 = ((r[used] - table[:, used]) ** 2).sum(axis=1)
    loglik = -d2 / (2 * sigma ** 2)
    w = np.exp(loglik - loglik.max())
    return w / w.sum()


def top3(probs, zones):
    return [(zones[i], round(float(probs[i]) * 100, 1)) for i in np.argsort(probs)[::-1][:3]]
