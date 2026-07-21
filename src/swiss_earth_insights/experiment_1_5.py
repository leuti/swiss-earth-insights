from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.mask import mask
from rasterio.plot import plotting_extent
from shapely.geometry import mapping

from .analysis import (
    INVALID_SCL_CLASSES,
    SCL_CLASS_NAMES,
    calculate_ndvi,
    valid_scl_mask,
    write_single_band,
)
from .cdse import (
    PROCESS_URL,
    REFLECTANCE_BANDS,
    download_measurement_rasters,
    get_access_token,
)
from .config import Settings
from .geocoding import geocode_official_addresses
from .zones import fetch_building_zones

REFERENCE_QUERIES = [
    "Leisibüelstrasse 121, 8708 Männedorf",
    "Im Hänsi 1, 8708 Männedorf",
]


def _mask_to_zones(
    source: Path, zones: gpd.GeoDataFrame
) -> tuple[np.ndarray, dict[str, object]]:
    with rasterio.open(source) as dataset:
        local = zones.to_crs(dataset.crs)
        data, transform = mask(
            dataset,
            [mapping(geometry) for geometry in local.geometry],
            crop=True,
            filled=True,
            nodata=0,
        )
        profile = dataset.profile.copy()
        profile.update(
            height=data.shape[1],
            width=data.shape[2],
            transform=transform,
            compress="deflate",
        )
    return data, profile


def _write_multiband(
    destination: Path, data: np.ndarray, profile: dict[str, object]
) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(destination, "w", **profile) as target:
        target.write(data)


def _create_map(
    rgb_path: Path,
    ndvi_path: Path,
    zones: gpd.GeoDataFrame,
    municipality: gpd.GeoDataFrame,
    references: gpd.GeoDataFrame,
    destination: Path,
) -> None:
    with rasterio.open(rgb_path) as rgb_ds, rasterio.open(ndvi_path) as ndvi_ds:
        rgb = rgb_ds.read()
        ndvi = ndvi_ds.read(1, masked=True)
        extent = plotting_extent(rgb_ds)
        display = np.moveaxis(rgb, 0, -1)
        valid = np.isfinite(display) & (display > 0)
        values = display[valid]
        high = np.percentile(values, 98) if values.size else 1
        display = np.clip(display / max(float(high), 0.01), 0, 1)
        crs = rgb_ds.crs

    boundary = municipality.to_crs(crs)
    local_zones = zones.to_crs(crs)
    local_refs = references.to_crs(crs) if not references.empty else references
    fig, axes = plt.subplots(1, 2, figsize=(15, 7))
    axes[0].imshow(display, extent=extent)
    local_zones.boundary.plot(ax=axes[0], color="#facc15", linewidth=0.7)
    boundary.boundary.plot(ax=axes[0], color="#ef4444", linewidth=1.4)
    if not local_refs.empty:
        local_refs.plot(ax=axes[0], color="#22d3ee", marker="*", markersize=90)
    axes[0].set_title("Real Sentinel-2 L2A reflectance · RGB")
    image = axes[1].imshow(ndvi, extent=extent, cmap="RdYlGn", vmin=-0.2, vmax=0.9)
    local_zones.boundary.plot(ax=axes[1], color="#111827", linewidth=0.5)
    boundary.boundary.plot(ax=axes[1], color="#ef4444", linewidth=1.4)
    if not local_refs.empty:
        local_refs.plot(ax=axes[1], color="#2563eb", marker="*", markersize=90)
    axes[1].set_title("NDVI from numeric B08 and B04 reflectance")
    fig.colorbar(image, ax=axes[1], fraction=0.046, pad=0.04)
    for axis in axes:
        axis.set_xlabel("LV95 Easting (m)")
        axis.set_ylabel("LV95 Northing (m)")
    fig.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=180, bbox_inches="tight")
    plt.close(fig)


def run_experiment_1_5(settings: Settings) -> dict[str, object]:
    municipality_path = (
        settings.data_dir / "reference" / "maennedorf_municipality.geojson"
    )
    selected_path = settings.data_dir / "interim" / "selected_item.json"
    if not municipality_path.exists() or not selected_path.exists():
        raise RuntimeError("Run Experiment 1 before Experiment 1.5")
    municipality = gpd.read_file(municipality_path)
    selected = json.loads(selected_path.read_text(encoding="utf-8"))["selected_item"]

    zones, zone_provenance = fetch_building_zones(municipality)
    zones_path = settings.data_dir / "reference" / "maennedorf_building_zones.gpkg"
    zones.to_file(zones_path, driver="GPKG")
    zone_provenance_path = (
        settings.data_dir / "reference" / "maennedorf_building_zones_provenance.json"
    )
    zone_provenance_path.write_text(
        json.dumps(zone_provenance, indent=2), encoding="utf-8"
    )

    references, reference_provenance = geocode_official_addresses(REFERENCE_QUERIES)
    references_path = (
        settings.data_dir / "reference" / "maennedorf_validation_locations.geojson"
    )
    if not references.empty:
        references.to_file(references_path, driver="GeoJSON")
    reference_provenance_path = (
        settings.data_dir
        / "reference"
        / "maennedorf_validation_locations_provenance.json"
    )
    reference_provenance_path.write_text(
        json.dumps(reference_provenance, indent=2), encoding="utf-8"
    )

    client_id = os.environ.get("CDSE_CLIENT_ID")
    client_secret = os.environ.get("CDSE_CLIENT_SECRET")
    if not client_id or not client_secret:
        blocked_summary = {
            "completed_at_utc": datetime.now(UTC).isoformat(),
            "status": "blocked",
            "blocker": "missing_personal_cdse_oauth_client",
            "required_environment_variables": [
                "CDSE_CLIENT_ID",
                "CDSE_CLIENT_SECRET",
            ],
            "building_zones": zone_provenance,
            "reference_locations": reference_provenance,
            "measurement_raster_produced": False,
            "ready_for_experiment_2": False,
        }
        summary_path = (
            settings.outputs_dir / "tables" / "experiment_1_5_summary.json"
        )
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(
            json.dumps(blocked_summary, indent=2), encoding="utf-8"
        )
        raise RuntimeError(
            "CDSE_CLIENT_ID and CDSE_CLIENT_SECRET are required. Create an OAuth "
            "client in the Copernicus Data Space Sentinel Hub dashboard."
        )
    token = get_access_token(client_id, client_secret)
    sensing_time = selected["properties"]["datetime"]
    sensing_date = sensing_time[:10]
    raw_reflectance = settings.data_dir / "raw" / "experiment_1_5_reflectance.tif"
    raw_scl = settings.data_dir / "raw" / "experiment_1_5_scl.tif"
    download_measurement_rasters(
        token, municipality, sensing_date, raw_reflectance, raw_scl
    )

    reflectance, reflectance_profile = _mask_to_zones(raw_reflectance, zones)
    scl, scl_profile = _mask_to_zones(raw_scl, zones)
    if reflectance.shape[1:] != scl.shape[1:]:
        raise RuntimeError("Reflectance and SCL grids are not aligned")
    valid = valid_scl_mask(scl[0]) & np.any(reflectance != 0, axis=0)
    masked_reflectance = reflectance.astype("float32")
    masked_reflectance[:, ~valid] = np.nan

    processed = settings.data_dir / "processed"
    measurement_path = processed / "maennedorf_l2a_reflectance_10m.tif"
    _write_multiband(measurement_path, masked_reflectance, reflectance_profile)
    scl_path = processed / "maennedorf_scl_10m.tif"
    _write_multiband(scl_path, scl, scl_profile)
    validity_path = processed / "maennedorf_validity_mask_10m.tif"
    write_single_band(
        validity_path, valid.astype("uint8"), scl_profile, dtype="uint8", nodata=0
    )

    rgb_path = settings.outputs_dir / "rasters" / "maennedorf_rgb_10m.tif"
    rgb = masked_reflectance[[2, 1, 0]]
    rgb_profile = reflectance_profile.copy()
    rgb_profile.update(count=3, dtype="float32", nodata=np.nan)
    _write_multiband(rgb_path, rgb, rgb_profile)
    ndvi = calculate_ndvi(masked_reflectance[2], masked_reflectance[3], valid)
    ndvi_path = settings.outputs_dir / "rasters" / "maennedorf_ndvi_10m.tif"
    write_single_band(
        ndvi_path, ndvi, reflectance_profile, dtype="float32", nodata=np.nan
    )
    output_scl_path = settings.outputs_dir / "rasters" / "maennedorf_scl_10m.tif"
    _write_multiband(output_scl_path, scl, scl_profile)

    map_path = settings.outputs_dir / "maps" / "experiment_1_5_measurements.png"
    _create_map(
        rgb_path, ndvi_path, zones, municipality, references, map_path
    )
    inside = np.any(reflectance != 0, axis=0)
    total = int(inside.sum())
    valid_count = int((valid & inside).sum())
    class_counts = {
        SCL_CLASS_NAMES.get(int(value), str(int(value))): int(count)
        for value, count in zip(*np.unique(scl[0][inside], return_counts=True))
    }
    summary: dict[str, object] = {
        "completed_at_utc": datetime.now(UTC).isoformat(),
        "status": "success",
        "item_id": selected["id"],
        "sensing_time": sensing_time,
        "access_method": "Copernicus Data Space Sentinel Hub Process API",
        "process_api": PROCESS_URL,
        "source_asset_identifiers": {
            band: selected.get("assets", {}).get(
                f"{band}_{'10m' if band in {'B02', 'B03', 'B04', 'B08'} else '20m'}",
                {},
            ).get("href")
            for band in (*REFLECTANCE_BANDS, "SCL")
        },
        "crs": str(reflectance_profile["crs"]),
        "pixel_size_m": {
            "x": abs(float(reflectance_profile["transform"].a)),
            "y": abs(float(reflectance_profile["transform"].e)),
        },
        "width": int(reflectance.shape[2]),
        "height": int(reflectance.shape[1]),
        "bands": list(REFLECTANCE_BANDS),
        "original_source_resolution_m": {
            "B02": 10,
            "B03": 10,
            "B04": 10,
            "B08": 10,
            "B11": 20,
            "B12": 20,
            "SCL": 20,
        },
        "resampling": {
            "reflectance": "Sentinel Hub BILINEAR to 10 m",
            "SCL": "Sentinel Hub NEAREST to 10 m",
        },
        "invalid_scl_classes": {
            str(value): SCL_CLASS_NAMES[value]
            for value in sorted(INVALID_SCL_CLASSES)
        },
        "valid_pixels": valid_count,
        "masked_pixels": total - valid_count,
        "valid_percent": round(valid_count / total * 100, 3),
        "masked_percent": round((total - valid_count) / total * 100, 3),
        "scl_class_counts": class_counts,
        "building_zones": zone_provenance,
        "reference_locations": reference_provenance,
        "outputs": {
            "rgb": str(rgb_path.relative_to(settings.root)),
            "ndvi": str(ndvi_path.relative_to(settings.root)),
            "scl": str(output_scl_path.relative_to(settings.root)),
            "validity_mask": str(validity_path.relative_to(settings.root)),
            "map": str(map_path.relative_to(settings.root)),
        },
    }
    summary_path = (
        settings.outputs_dir / "tables" / "experiment_1_5_summary.json"
    )
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
