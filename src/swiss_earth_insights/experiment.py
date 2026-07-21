from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime

from .boundaries import (
    create_provisional_aoi,
    download_and_extract,
    extract_municipality,
)
from .catalog import metadata_table, search_items, write_provenance
from .config import Settings
from .visualise import create_overview_map, download_quicklook


def run_experiment_1(settings: Settings) -> dict[str, object]:
    for directory in [
        settings.data_dir / "raw",
        settings.data_dir / "interim",
        settings.data_dir / "reference",
        settings.outputs_dir / "maps",
        settings.outputs_dir / "tables",
    ]:
        directory.mkdir(parents=True, exist_ok=True)

    gpkg = download_and_extract(
        settings.boundaries_url, settings.data_dir / "raw" / "swissboundaries3d"
    )
    municipality = extract_municipality(gpkg, settings.municipality_name)
    municipality_wgs84 = municipality.to_crs(4326)
    municipality_path = (
        settings.data_dir / "reference" / "maennedorf_municipality.geojson"
    )
    municipality_wgs84.to_file(municipality_path, driver="GeoJSON")

    aoi = create_provisional_aoi(
        municipality, settings.provisional_inward_buffer_m
    )
    aoi_path = (
        settings.data_dir
        / "reference"
        / "maennedorf_settlement_aoi_provisional.geojson"
    )
    aoi.to_file(aoi_path, driver="GeoJSON")

    items = search_items(
        settings.stac_url,
        settings.collection,
        municipality_wgs84,
        settings.start,
        settings.end,
        settings.max_cloud_cover,
        settings.limit,
    )
    if not items:
        raise RuntimeError("No intersecting Sentinel-2 L2A items found")
    table = metadata_table(items)
    table_path = settings.data_dir / "interim" / "sentinel_2_catalog.csv"
    table.to_csv(table_path, index=False)

    selected = items[0]
    query = {
        "collection": settings.collection,
        "start": settings.start,
        "end": settings.end,
        "max_cloud_cover": settings.max_cloud_cover,
        "limit": settings.limit,
        "bbox": list(municipality_wgs84.total_bounds),
    }
    item_path = settings.data_dir / "interim" / "selected_item.json"
    write_provenance(selected, item_path, query)
    quicklook = download_quicklook(selected)
    map_path = settings.outputs_dir / "maps" / "experiment_1_real_acquisition.png"
    create_overview_map(
        selected, quicklook, municipality_wgs84, aoi, map_path
    )

    summary = {
        "completed_at_utc": datetime.now(UTC).isoformat(),
        "municipality": settings.municipality_name,
        "municipality_area_km2": round(
            municipality.to_crs(2056).geometry.area.sum() / 1_000_000, 3
        ),
        "provisional_aoi_area_km2": round(
            aoi.to_crs(2056).geometry.area.sum() / 1_000_000, 3
        ),
        "catalog_items": len(items),
        "selected_item_id": selected["id"],
        "selected_datetime": selected["properties"].get("datetime"),
        "selected_cloud_cover_percent": selected["properties"].get(
            "eo:cloud_cover"
        ),
        "outputs": {
            "municipality": str(municipality_path.relative_to(settings.root)),
            "provisional_aoi": str(aoi_path.relative_to(settings.root)),
            "catalog": str(table_path.relative_to(settings.root)),
            "selected_item": str(item_path.relative_to(settings.root)),
            "map": str(map_path.relative_to(settings.root)),
        },
        "settings": {
            key: str(value) if key == "root" else value
            for key, value in asdict(settings).items()
        },
    }
    summary_path = settings.outputs_dir / "tables" / "experiment_1_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary

