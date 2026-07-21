from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import shape


def search_items(
    stac_url: str,
    collection: str,
    aoi: gpd.GeoDataFrame,
    start: str,
    end: str,
    max_cloud_cover: float,
    limit: int,
) -> list[dict[str, Any]]:
    geometry = aoi.to_crs(4326).geometry.union_all()
    payload = {
        "collections": [collection],
        "bbox": list(geometry.bounds),
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": max_cloud_cover}},
        "limit": limit,
    }
    response = requests.post(
        f"{stac_url.rstrip('/')}/search", json=payload, timeout=60
    )
    response.raise_for_status()
    candidates = response.json().get("features", [])
    intersecting = [
        item for item in candidates if shape(item["geometry"]).intersects(geometry)
    ]
    return sorted(
        intersecting,
        key=lambda item: (
            float(item["properties"].get("eo:cloud_cover", 100)),
            item["properties"].get("datetime", ""),
        ),
    )


def metadata_table(items: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for item in items:
        props = item["properties"]
        rows.append(
            {
                "item_id": item["id"],
                "datetime": props.get("datetime"),
                "cloud_cover_percent": props.get("eo:cloud_cover"),
                "platform": props.get("platform"),
                "tile": props.get("grid:code") or props.get("s2:mgrs_tile"),
                "processing_level": props.get("processing:level"),
                "thumbnail_url": item.get("assets", {})
                .get("thumbnail", {})
                .get("href"),
            }
        )
    return pd.DataFrame(rows)


def write_provenance(
    item: dict[str, Any], destination: Path, query_parameters: dict[str, Any]
) -> None:
    record = {
        "accessed_at_utc": datetime.now(UTC).isoformat(),
        "query": query_parameters,
        "selected_item": item,
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(record, indent=2), encoding="utf-8")

