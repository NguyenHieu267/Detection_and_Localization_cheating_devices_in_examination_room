from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
def csv_path(value):
    return str((PROJECT_ROOT / Path(value).expanduser()).resolve())


load_dotenv(PROJECT_ROOT / ".env")


COLLECTION_DURATION_S = int(os.getenv("COLLECTION_DURATION_S", "30"))
COLLECTION_RECEIVE_WAIT_MS = int(os.getenv("COLLECTION_RECEIVE_WAIT_MS", "3000"))
if COLLECTION_DURATION_S < 1 or COLLECTION_RECEIVE_WAIT_MS < 0:
    raise ValueError("Collection duration must be positive; wait times must be non-negative")


@dataclass(frozen=True)
class Settings:
    # MQTT
    mqtt_host: str = os.getenv("MQTT_HOST", "127.0.0.1")
    mqtt_port: int = int(os.getenv("MQTT_PORT", "1883"))
    mqtt_username: str = os.getenv("MQTT_USERNAME", "")
    mqtt_password: str = os.getenv("MQTT_PASSWORD", "")
    mqtt_client_id: str = os.getenv("MQTT_CLIENT_ID", "rf-gateway-mvp")
    observation_topic: str = "rf/v1/nodes/+/observation"
    ready_topic: str = "rf/v1/nodes/+/ready"

    # Epoch reconstruction.
    epoch_timeout_ms: int = int(os.getenv("EPOCH_TIMEOUT_MS", "1800"))
    min_overlap_ms: int = int(os.getenv("MIN_OVERLAP_MS", "600"))
    max_mqtt_bytes: int = 65536

    # CSV files; paths are resolved relative to the project, independent of terminal cwd.
    collection_csv_path: str = csv_path(os.getenv("COLLECTION_CSV_PATH", "database/dataset-raw.csv"))
    realtime_csv_path: str = csv_path(os.getenv("REALTIME_CSV_PATH", "database/localization.csv"))

    # Bayes fingerprint: ROOM_KEY is a room in gateway/groundtruth.json; its fingerprints
    # come from gateway/prepare_data.py. Sigma 8 dB had the lowest cross-day log-loss.
    room_key: str = os.getenv("ROOM_KEY", "401_2")
    bayes_sigma_db: float = float(os.getenv("BAYES_SIGMA_DB", "8"))
    min_nodes: int = int(os.getenv("MIN_NODES", "3"))

    # First-test device focus. The firmware may still publish every device;
    # the gateway localizes only this one when a target is configured.
    target_device_mac: str = os.getenv("TARGET_DEVICE_MAC", "")
    target_device_token: str = os.getenv("TARGET_DEVICE_TOKEN", "")
    device_token_salt: str = os.getenv("DEVICE_TOKEN_SALT", "secret-key")

    # When false, gateway localizes every observed device.
    localize_target_only: bool = os.getenv("LOCALIZE_TARGET_ONLY", "true").lower() in {
        "1", "true", "yes", "on"
    }

    # Node is considered offline when no MQTT message has been received for
    # this duration. Nodes normally publish one observation every epoch.
    node_offline_timeout_ms: int = int(os.getenv("NODE_OFFLINE_TIMEOUT_MS", "3500"))

    max_ws_clients: int = int(os.getenv("MAX_WS_CLIENTS", "64"))

    @property
    def fingerprint_path(self) -> str:
        return str(PROJECT_ROOT / "gateway" / "output" / f"fingerprint_{self.room_key}.json")


EXPECTED_NODE_IDS = ("ESP01", "ESP02", "ESP03", "ESP04")


DEFAULT_SETTINGS = Settings()
