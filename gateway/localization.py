from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np

from bayes import GROUNDTRUTH, NODES, desk_cells, desk_positions, probabilities, top3
from config import Settings


@dataclass(frozen=True)
class LocalizationEstimate:
    zone_id: str
    x_m: float
    y_m: float
    top3: list[tuple[str, float]]
    nodes_used: int


def room_payload(room_key: str) -> dict:
    """Desks, nodes and podium of the room in the ground-truth coordinates (metres)."""
    cell = GROUNDTRUTH["cell_m"]
    size = GROUNDTRUTH["cells"] * cell
    room = GROUNDTRUTH["rooms"][room_key]
    centres = desk_positions(room)
    desks = [{"zone_id": zone, "x_m": centres[zone][0], "y_m": centres[zone][1],
              "x0_m": round((c0 - 1) * cell, 3), "y0_m": round((r0 - 1) * cell, 3),
              "width_m": round((c1 - c0 + 1) * cell, 3), "length_m": round((r1 - r0 + 1) * cell, 3)}
             for zone, (c0, c1, r0, r1) in desk_cells(room).items()]
    return {"room_key": room_key, "description": room["description"], "width_m": size, "length_m": size,
            "cell_m": cell, "cells": GROUNDTRUTH["cells"], "origin": GROUNDTRUTH["origin"],
            "podium": "bottom", "nodes": GROUNDTRUTH["nodes"], "desks": desks}


class BayesLocalizationEngine:
    """Top-3 desks with probabilities from the fingerprints written by prepare_data.py."""

    def __init__(self, settings: Settings):
        self.settings = settings
        path = Path(settings.fingerprint_path)
        if not path.is_file():
            raise FileNotFoundError(f"{path} missing; run gateway/prepare_data.py first")
        desks = json.loads(path.read_text(encoding="utf-8"))["desks"]
        self.zones = [d["zone"] for d in desks]
        self.table = np.array([d["fingerprint"] for d in desks])
        self.xy = np.array([[d["x_m"], d["y_m"]] for d in desks])

    def localize(self, rssi_by_node: dict[str, float]) -> LocalizationEstimate | None:
        """Use only the nodes with data; below MIN_NODES there is no estimate."""
        r = np.array([rssi_by_node.get(node, np.nan) for node in NODES], dtype=float)
        used = int(np.isfinite(r).sum())
        if used < self.settings.min_nodes:
            return None
        probs = probabilities(r, self.table, self.settings.bayes_sigma_db)
        x, y = probs @ self.xy
        best = top3(probs, self.zones)
        return LocalizationEstimate(best[0][0], float(x), float(y), best, used)
