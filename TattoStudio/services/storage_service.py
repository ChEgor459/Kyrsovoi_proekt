"""One local storage root for settings, project images and backup files."""
import os
from pathlib import Path


def data_directory():
    configured = os.environ.get("TATTOO_DATA_DIR")
    return Path(configured).expanduser().resolve() if configured else Path(__file__).resolve().parents[1] / "data"
