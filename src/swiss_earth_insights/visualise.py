from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any

import geopandas as gpd
import matplotlib.pyplot as plt
import requests
from PIL import Image
from shapely.geometry import shape


def download_quicklook(item: dict[str, Any]) -> Image.Image:
    href = item.get("assets", {}).get("thumbnail", {}).get("href")
    if not href:
        raise RuntimeError("Selected STAC item has no thumbnail asset")
    response = requests.get(href, timeout=60)
    response.raise_for_status()
    return Image.open(BytesIO(response.content)).convert("RGB")


def create_overview_map(
    item: dict[str, Any],
    quicklook: Image.Image,
    municipality: gpd.GeoDataFrame,
    aoi: gpd.GeoDataFrame,
    destination: Path,
) -> None:
    footprint = gpd.GeoDataFrame(
        {"item_id": [item["id"]]}, geometry=[shape(item["geometry"])], crs=4326
    )
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))
    axes[0].imshow(quicklook)
    axes[0].set_title("Official Sentinel-2 quicklook\n(real acquisition, full tile)")
    axes[0].axis("off")

    footprint.boundary.plot(ax=axes[1], color="#6b7280", linewidth=1)
    municipality.to_crs(4326).boundary.plot(
        ax=axes[1], color="#dc2626", linewidth=2, label="Männedorf municipality"
    )
    aoi.to_crs(4326).boundary.plot(
        ax=axes[1], color="#2563eb", linewidth=2, label="Provisional AOI"
    )
    minx, miny, maxx, maxy = municipality.to_crs(4326).total_bounds
    padx, pady = (maxx - minx) * 0.15, (maxy - miny) * 0.15
    axes[1].set_xlim(minx - padx, maxx + padx)
    axes[1].set_ylim(miny - pady, maxy + pady)
    axes[1].set_title(
        f"Acquisition footprint and study area\n{item['properties'].get('datetime')}"
    )
    axes[1].set_xlabel("Longitude")
    axes[1].set_ylabel("Latitude")
    axes[1].legend()
    axes[1].grid(alpha=0.25)
    cloud = item["properties"].get("eo:cloud_cover")
    fig.suptitle(f"{item['id']} · metadata cloud cover {cloud:.2f}%")
    fig.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=180, bbox_inches="tight")
    plt.close(fig)

