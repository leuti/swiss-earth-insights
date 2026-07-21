from __future__ import annotations

import math
from pathlib import Path

import geopandas as gpd
import rasterio
import requests
from rasterio.io import MemoryFile
from rasterio.warp import Resampling, calculate_default_transform, reproject

TOKEN_URL = (
    "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/"
    "protocol/openid-connect/token"
)
PROCESS_URL = "https://sh.dataspace.copernicus.eu/process/v1"

REFLECTANCE_BANDS = ("B02", "B03", "B04", "B08", "B11", "B12")

# The Sentinel Hub Process API does not support Swiss LV95 (EPSG:2056) as a
# request CRS (https://docs.sentinel-hub.com/api/latest/api/process/crs/), so
# data is requested in UTM zone 32N, which covers Männedorf, and reprojected
# to EPSG:2056 locally to match the rest of the pipeline's reference data.
REQUEST_CRS_EPSG = 32632
OUTPUT_CRS_EPSG = 2056


def get_access_token(
    client_id: str, client_secret: str, session: requests.Session | None = None
) -> str:
    client = session or requests.Session()
    response = client.post(
        TOKEN_URL,
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        },
        timeout=60,
    )
    response.raise_for_status()
    return str(response.json()["access_token"])


def _request_payload(
    aoi: gpd.GeoDataFrame,
    date: str,
    *,
    scl: bool,
    resolution_m: int = 10,
) -> dict[str, object]:
    minx, miny, maxx, maxy = aoi.to_crs(REQUEST_CRS_EPSG).total_bounds
    width = math.ceil((maxx - minx) / resolution_m)
    height = math.ceil((maxy - miny) / resolution_m)
    if scl:
        evalscript = """
//VERSION=3
function setup() {
  return {
    input: [{bands: ["SCL"]}],
    output: {bands: 1, sampleType: "UINT8"}
  };
}
function evaluatePixel(s) { return [s.SCL]; }
""".strip()
    else:
        names = ", ".join(f'"{band}"' for band in REFLECTANCE_BANDS)
        values = ", ".join(f"s.{band}" for band in REFLECTANCE_BANDS)
        evalscript = f"""
//VERSION=3
function setup() {{
  return {{
    input: [{{bands: [{names}], units: "REFLECTANCE"}}],
    output: {{bands: {len(REFLECTANCE_BANDS)}, sampleType: "FLOAT32"}}
  }};
}}
function evaluatePixel(s) {{ return [{values}]; }}
""".strip()
    return {
        "input": {
            "bounds": {
                "bbox": [float(minx), float(miny), float(maxx), float(maxy)],
                "properties": {
                    "crs": (
                        "http://www.opengis.net/def/crs/EPSG/0/"
                        f"{REQUEST_CRS_EPSG}"
                    )
                },
            },
            "data": [
                {
                    "type": "sentinel-2-l2a",
                    "dataFilter": {
                        "timeRange": {
                            "from": f"{date}T00:00:00Z",
                            "to": f"{date}T23:59:59Z",
                        },
                        "mosaickingOrder": "leastCC",
                    },
                    "processing": {"upsampling": "BILINEAR" if not scl else "NEAREST"},
                }
            ],
        },
        "output": {
            "width": width,
            "height": height,
            "responses": [
                {"identifier": "default", "format": {"type": "image/tiff"}}
            ],
        },
        "evalscript": evalscript,
    }


def _reproject_to_output_crs(
    content: bytes, destination: Path, *, resampling: Resampling
) -> None:
    with MemoryFile(content) as memfile, memfile.open() as source:
        dst_crs = f"EPSG:{OUTPUT_CRS_EPSG}"
        transform, width, height = calculate_default_transform(
            source.crs,
            dst_crs,
            source.width,
            source.height,
            *source.bounds,
            resolution=(10, 10),
        )
        profile = source.profile.copy()
        profile.update(crs=dst_crs, transform=transform, width=width, height=height)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(destination, "w", **profile) as target:
            for band in range(1, source.count + 1):
                reproject(
                    source=rasterio.band(source, band),
                    destination=rasterio.band(target, band),
                    src_transform=source.transform,
                    src_crs=source.crs,
                    dst_transform=transform,
                    dst_crs=dst_crs,
                    resampling=resampling,
                )


def download_measurement_rasters(
    token: str,
    aoi: gpd.GeoDataFrame,
    date: str,
    reflectance_path: Path,
    scl_path: Path,
    session: requests.Session | None = None,
) -> None:
    client = session or requests.Session()
    headers = {"Authorization": f"Bearer {token}"}
    jobs = (
        (reflectance_path, False, Resampling.bilinear),
        (scl_path, True, Resampling.nearest),
    )
    for destination, is_scl, resampling in jobs:
        response = client.post(
            PROCESS_URL,
            headers=headers,
            json=_request_payload(aoi, date, scl=is_scl),
            timeout=180,
        )
        response.raise_for_status()
        _reproject_to_output_crs(response.content, destination, resampling=resampling)
