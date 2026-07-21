from __future__ import annotations

from datetime import UTC, datetime
from io import BytesIO
from typing import Any

import geopandas as gpd
import requests

BUILDING_ZONE_WFS = "https://maps.zh.ch/wfs/OGDZHWFS"
BUILDING_ZONE_LAYER = "ms:ogd-0066_giszhpub_bauzone_f"


def fetch_building_zones(
    municipality: gpd.GeoDataFrame, session: requests.Session | None = None
) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    metric = municipality.to_crs(2056)
    minx, miny, maxx, maxy = metric.total_bounds
    client = session or requests.Session()
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": BUILDING_ZONE_LAYER,
        "bbox": f"{minx},{miny},{maxx},{maxy},urn:ogc:def:crs:EPSG::2056",
        "srsName": "EPSG:2056",
    }
    response = client.get(BUILDING_ZONE_WFS, params=params, timeout=120)
    response.raise_for_status()
    zones = gpd.read_file(BytesIO(response.content))
    if zones.crs is None:
        raise RuntimeError("Building-zone WFS response has no CRS")
    clipped = gpd.clip(zones.to_crs(2056), metric).reset_index(drop=True)
    if clipped.empty:
        raise RuntimeError("Official WFS returned no building zones for Männedorf")
    provenance = {
        "dataset": "Bauzonen in den Gemeinden (Datensatz 66.2)",
        "publisher": "Kanton Zürich, Amt für Raumentwicklung",
        "service_url": BUILDING_ZONE_WFS,
        "layer": BUILDING_ZONE_LAYER,
        "licence": (
            "Kanton Zürich Open Government Data: unrestricted commercial and "
            "non-commercial reuse; source attribution recommended"
        ),
        "data_date": "2024-12-31",
        "update_frequency": "annual",
        "geometry_type": ", ".join(sorted(clipped.geom_type.unique())),
        "source_crs": str(zones.crs),
        "output_crs": "EPSG:2056",
        "accessed_at_utc": datetime.now(UTC).isoformat(),
        "feature_count": len(clipped),
    }
    return clipped, provenance
