from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box, mapping

from swiss_earth_insights.analysis import (
    calculate_ndvi,
    clip_raster,
    valid_scl_mask,
)


def test_scl_mask_rejects_invalid_classes() -> None:
    scl = np.array([[0, 3, 4, 5, 8, 9, 10, 11]], dtype="uint8")
    assert valid_scl_mask(scl).tolist() == [
        [False, False, True, True, False, False, False, False]
    ]


def test_ndvi_handles_invalid_and_zero_denominator() -> None:
    red = np.array([[1, 0, 2]], dtype="float32")
    nir = np.array([[3, 0, 6]], dtype="float32")
    valid = np.array([[True, True, False]])
    result = calculate_ndvi(red, nir, valid)
    assert result[0, 0] == 0.5
    assert np.isnan(result[0, 1])
    assert np.isnan(result[0, 2])


def test_clip_raster_preserves_crs_and_pixel_size(tmp_path: Path) -> None:
    source = tmp_path / "source.tif"
    destination = tmp_path / "clipped.tif"
    profile = {
        "driver": "GTiff",
        "height": 10,
        "width": 10,
        "count": 1,
        "dtype": "uint16",
        "crs": "EPSG:2056",
        "transform": from_origin(2_690_000, 1_240_000, 10, 10),
    }
    with rasterio.open(source, "w", **profile) as dataset:
        dataset.write(np.ones((1, 10, 10), dtype="uint16"))
    geometry = mapping(box(2_690_020, 1_239_920, 2_690_080, 1_239_980))
    clip_raster(source, destination, [geometry])
    with rasterio.open(destination) as dataset:
        assert dataset.crs.to_epsg() == 2056
        assert dataset.res == (10.0, 10.0)
        assert dataset.width == 6
        assert dataset.height == 6
