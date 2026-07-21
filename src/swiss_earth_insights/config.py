from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    root: Path
    stac_url: str = "https://stac.dataspace.copernicus.eu/v1"
    collection: str = "sentinel-2-l2a"
    boundaries_url: str = (
        "https://data.geo.admin.ch/ch.swisstopo.swissboundaries3d/"
        "swissboundaries3d_2026-01/"
        "swissboundaries3d_2026-01_2056_5728.gpkg.zip"
    )
    municipality_name: str = "Männedorf"
    start: str = "2025-06-01"
    end: str = "2025-09-30"
    max_cloud_cover: float = 20.0
    limit: int = 50
    provisional_inward_buffer_m: float = 150.0

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def outputs_dir(self) -> Path:
        return self.root / "outputs"


def default_settings() -> Settings:
    return Settings(root=Path(__file__).resolve().parents[2])

