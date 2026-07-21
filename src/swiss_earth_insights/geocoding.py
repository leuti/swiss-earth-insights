from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import geopandas as gpd
import requests
from shapely.geometry import Point

GEOCODER_URL = "https://api3.geo.admin.ch/rest/services/api/SearchServer"


def geocode_official_addresses(
    queries: list[str], session: requests.Session | None = None
) -> tuple[gpd.GeoDataFrame, list[dict[str, Any]]]:
    client = session or requests.Session()
    features: list[dict[str, Any]] = []
    provenance: list[dict[str, Any]] = []
    for query in queries:
        response = client.get(
            GEOCODER_URL,
            params={"searchText": query, "type": "locations", "limit": 10},
            timeout=60,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        exact = [
            result
            for result in results
            if result.get("attrs", {}).get("origin") == "address"
            and "männedorf" in result.get("attrs", {}).get("label", "").casefold()
        ]
        if not exact:
            provenance.append(
                {
                    "query": query,
                    "status": "unresolved",
                    "candidate_count": len(results),
                }
            )
            continue
        chosen = exact[0]["attrs"]
        features.append(
            {
                "query": query,
                "label": chosen["label"].replace("<b>", "").replace("</b>", ""),
                "feature_id": chosen.get("featureId"),
                "source_origin": chosen.get("origin"),
                "geometry": Point(float(chosen["lon"]), float(chosen["lat"])),
            }
        )
        provenance.append(
            {
                "query": query,
                "status": "resolved",
                "returned_label": chosen.get("label"),
                "feature_id": chosen.get("featureId"),
                "longitude": chosen.get("lon"),
                "latitude": chosen.get("lat"),
            }
        )
    frame = gpd.GeoDataFrame(features, geometry="geometry", crs=4326)
    accessed = datetime.now(UTC).isoformat()
    for record in provenance:
        record["source_url"] = GEOCODER_URL
        record["accessed_at_utc"] = accessed
    return frame, provenance
