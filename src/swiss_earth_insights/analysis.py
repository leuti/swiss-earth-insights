from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from rasterio.mask import mask

INVALID_SCL_CLASSES = frozenset({0, 1, 3, 8, 9, 10, 11})
SCL_CLASS_NAMES = {
    0: "no_data",
    1: "saturated_or_defective",
    2: "dark_area_pixels",
    3: "cloud_shadows",
    4: "vegetation",
    5: "not_vegetated",
    6: "water",
    7: "unclassified",
    8: "cloud_medium_probability",
    9: "cloud_high_probability",
    10: "thin_cirrus",
    11: "snow_or_ice",
}


def valid_scl_mask(
    scl: np.ndarray, invalid_classes: frozenset[int] = INVALID_SCL_CLASSES
) -> np.ndarray:
    return ~np.isin(scl, tuple(invalid_classes))


def calculate_ndvi(
    red: np.ndarray, nir: np.ndarray, valid: np.ndarray | None = None
) -> np.ndarray:
    red_float = red.astype("float32", copy=False)
    nir_float = nir.astype("float32", copy=False)
    denominator = nir_float + red_float
    result = np.full(red.shape, np.nan, dtype="float32")
    usable = np.isfinite(denominator) & (denominator != 0)
    if valid is not None:
        usable &= valid
    np.divide(nir_float - red_float, denominator, out=result, where=usable)
    return result


def clip_raster(
    source: Path, destination: Path, geometries: list[dict[str, object]]
) -> None:
    with rasterio.open(source) as dataset:
        data, transform = mask(dataset, geometries, crop=True)
        profile = dataset.profile.copy()
        profile.update(
            height=data.shape[1],
            width=data.shape[2],
            transform=transform,
            compress="deflate",
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(destination, "w", **profile) as target:
            target.write(data)


def write_single_band(
    destination: Path,
    data: np.ndarray,
    reference_profile: dict[str, object],
    *,
    dtype: str,
    nodata: float | int,
) -> None:
    profile = reference_profile.copy()
    profile.update(
        count=1, dtype=dtype, nodata=nodata, compress="deflate", driver="GTiff"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(destination, "w", **profile) as target:
        target.write(data.astype(dtype), 1)
