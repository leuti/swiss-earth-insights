from __future__ import annotations

import io
import unicodedata
import zipfile
from pathlib import Path

import geopandas as gpd
import pyogrio
import requests


def _normalise(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def download_and_extract(url: str, target_dir: Path) -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    archive = target_dir / "swissboundaries3d.zip"
    if not archive.exists():
        response = requests.get(url, timeout=120)
        response.raise_for_status()
        archive.write_bytes(response.content)
    with zipfile.ZipFile(io.BytesIO(archive.read_bytes())) as zipped:
        members = [name for name in zipped.namelist() if name.endswith(".gpkg")]
        if len(members) != 1:
            raise RuntimeError(f"Expected one GeoPackage, found {members}")
        output = target_dir / Path(members[0]).name
        if not output.exists():
            zipped.extract(members[0], target_dir)
            extracted = target_dir / members[0]
            if extracted != output:
                extracted.replace(output)
        return output


def extract_municipality(gpkg: Path, municipality_name: str) -> gpd.GeoDataFrame:
    target = _normalise(municipality_name)
    for layer_name, *_ in pyogrio.list_layers(gpkg):
        frame = gpd.read_file(gpkg, layer=layer_name)
        for column in frame.columns:
            if column == frame.geometry.name:
                continue
            matches = frame[column].astype(str).map(_normalise).eq(target)
            if matches.any():
                result = frame.loc[matches].copy()
                if result.crs is None:
                    raise RuntimeError(f"Layer {layer_name} has no CRS")
                return result
    raise LookupError(f"Municipality {municipality_name!r} not found")


def create_provisional_aoi(
    municipality: gpd.GeoDataFrame, inward_buffer_m: float
) -> gpd.GeoDataFrame:
    metric = municipality.to_crs(2056)
    geometry = metric.geometry.buffer(-inward_buffer_m)
    if geometry.is_empty.all():
        geometry = metric.geometry
    result = gpd.GeoDataFrame(
        {"name": ["Männedorf provisional AOI"], "method": ["inward buffer"]},
        geometry=[geometry.union_all()],
        crs=metric.crs,
    )
    return result.to_crs(4326)

