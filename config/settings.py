import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def get_vnstock_api_key(environ=None):
    """Accept the project's canonical name and the user's local alias."""
    environ = os.environ if environ is None else environ
    return environ.get("VNSTOCK_API_KEY") or environ.get("vnstock_api")


def publication_secret_values(environ=None):
    """Include obsolete credentials too, in case a local .env still contains them."""
    environ = os.environ if environ is None else environ
    suffix = re.compile(r'_(?:KEY|SECRET|TOKEN|USERNAME|PASSWORD)$')
    values = {value for name, value in environ.items() if value and suffix.search(name)}
    values.update(value for name in ('PENPOT_MCP_URL', 'vnstock_api') if (value := environ.get(name)))
    return values


@dataclass(frozen=True)
class Settings:
    data_source: str = field(default_factory=lambda: os.getenv("DATA_SOURCE", "dnse"))
    database_path: str = field(default_factory=lambda: os.getenv("DATABASE_PATH", str(ROOT / "data/liquidity.db")))
    history_catalog_path: str = field(default_factory=lambda: (
        os.getenv("HISTORY_CATALOG_PATH") or os.getenv("DNSE_DATABASE_PATH") or str(ROOT / (
            "data/compact/catalog.json" if (ROOT / "data/compact/catalog.json").exists() else "data/processed/dnse/normalized.db"
        ))
    ))
    interval: int = field(default_factory=lambda: int(os.getenv("COLLECTION_INTERVAL_SECONDS", "180")))
    stale_seconds: int = field(default_factory=lambda: int(os.getenv("STALE_AFTER_SECONDS", "600")))
    max_skew_seconds: int = field(default_factory=lambda: int(os.getenv("MAX_SNAPSHOT_SKEW_SECONDS", "60")))

