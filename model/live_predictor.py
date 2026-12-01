from collections import defaultdict, deque
import math
import joblib
import numpy as np
from feature_extraction import window_features, feature_names
import os


class OnlineLocator:
    def __init__(self, model_path, min_valid_rows_ratio=0.6):
        self.bundle = joblib.load(model_path)  # Load ONLY models you trust.
        self.model = self.bundle["model"]
        self.window_size = int(self.bundle["window_size"])
        self.feature_count = int(self.bundle.get("feature_count", 12))
        if self.bundle.get("feature_names") != feature_names(self.feature_count) and "feature_count" in self.bundle:
            raise ValueError("Model feature order does not match shared feature extraction")
        self.min_valid_rows_ratio = min_valid_rows_ratio
        self.buffers = defaultdict(lambda: deque(maxlen=self.window_size))
        self.last_timestamps = {}

    def add_vector(self, session, target_mac, timestamp_ms, vector):
        """A vector represents ONE target MAC and ONE 1-second bucket.

        Return a status dict while buffering, or coordinates after warm-up.
        Do not call separately for each ESP32: merge 4 RSSIs first.
        """
        if not isinstance(timestamp_ms, (int, np.integer)):
            raise ValueError("timestamp_ms must be a real integer UNIX epoch in milliseconds")
        if len(vector) != 4:
            raise ValueError("vector must have 4 RSSI fields, in ESP01..ESP04 order")
        key = (str(session), str(target_mac).lower())
        prior = self.last_timestamps.get(key)
        if prior is not None:
            dt = timestamp_ms - prior
            if dt <= 0:
                return {"status": "STALE_OR_DUPLICATE_TIMESTAMP"}
            if dt != 1000:
                self.buffers[key].clear()  # An old window is no longer continuous.
        self.last_timestamps[key] = timestamp_ms
        values = [float(v) if v is not None else np.nan for v in vector]
        buf = self.buffers[key]
        buf.append(values)
        if len(buf) < self.window_size:
            return {"status": "WARMING_UP", "collected": len(buf), "needed": self.window_size}
        a = np.asarray(buf, dtype=float)
        good_rows = np.isfinite(a).sum(axis=1) >= 3
        if good_rows.mean() < self.min_valid_rows_ratio:
            return {"status": "INSUFFICIENT_RSSI", "valid_rows":int(good_rows.sum())}
        f = window_features(a, self.feature_count)
        raw_x, raw_y = map(float, self.model.predict(f.reshape(1, -1))[0])
        width, length = self.bundle["room_width"], self.bundle["room_length"]
        x, y = float(np.clip(raw_x, 0, width)), float(np.clip(raw_y, 0, length))
        col = min(int(x/self.bundle["cell_width"]),self.bundle["grid_columns"]-1)
        rows = math.ceil(length / self.bundle["cell_length"] - 1e-9)
        row = min(int(y/self.bundle["cell_length"]), rows - 1)
        zone = f"Z{row*self.bundle['grid_columns']+col+1}"
        mapping = self.bundle.get("ground_truth_mapping", [])
        room_id = os.getenv("AI_ROOM_ID", "")
        if mapping:
            rooms = {item["room_id"] for item in mapping}
            if not room_id and len(rooms) != 1:
                raise ValueError("Set AI_ROOM_ID in .env to select the physical room")
            selected = [item for item in mapping if item["room_id"] == (room_id or next(iter(rooms)))]
            if not selected:
                raise ValueError("AI_ROOM_ID not present in model Ground Truth")
            zone = min(selected, key=lambda item: (x - float(item["true_x_m"])) ** 2 +
                       (y - float(item["true_y_m"])) ** 2)["Zone"]
        return {
            "status":"OK", "session":key[0],"target_mac":key[1],
            "timestamp_ms":int(timestamp_ms),
            "x_raw_m":round(raw_x,3), "y_raw_m":round(raw_y,3),
            "x_m":round(x,3), "y_m":round(y,3),
            "zone":zone,"trained_zone":zone in self.bundle["allowed_zones"],
            "inside_room_raw":0<=raw_x<=width and 0<=raw_y<=length,
        }
