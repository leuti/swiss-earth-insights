from __future__ import annotations

import geopandas as gpd
from shapely.geometry import box

from swiss_earth_insights.boundaries import create_provisional_aoi


def test_provisional_aoi_is_smaller_and_wgs84() -> None:
    municipality = gpd.GeoDataFrame(
        {"name": ["Männedorf"]},
        geometry=[box(2_690_000, 1_230_000, 2_692_000, 1_232_000)],
        crs=2056,
    )
    aoi = create_provisional_aoi(municipality, 100)
    assert aoi.crs.to_epsg() == 4326
    assert aoi.to_crs(2056).geometry.area.sum() < municipality.geometry.area.sum()

