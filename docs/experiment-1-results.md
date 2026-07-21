# Experiment 1 results

Status: **successfully executed on 20 July 2026**.

## Live result

The default query covered 1 June–30 September 2025, allowed less than 20%
tile-level cloud cover and returned 21 geometrically intersecting candidates
within the first 50 catalogue results.

Selected acquisition:

- item:
  `S2B_MSIL2A_20250808T101559_N0511_R065_T32TMT_20250808T142623`
- sensing time: 8 August 2025 at 10:15:59 UTC
- metadata cloud cover: 0.001498%
- municipality area from the selected official polygon: 4.767 km²
- provisional inward-buffer AOI: 3.407 km²

The run produced the authoritative municipality GeoJSON, provisional AOI,
catalogue CSV, full selected STAC record with provenance, JSON summary and a
PNG overview map. The map visibly confirms that the selected Sentinel-2 tile
contains Männedorf.

## Assumptions and known hurdles

- The settlement AOI is provisional and unsuitable for construction claims.
- CDSE STAC metadata and quicklooks are public, but direct science-band HTTPS
  assets declare OIDC authentication. That authentication belongs to later
  experiments and is not hidden behind mock data here.
- The official quicklook is a low-resolution visual overview, not a
  measurement raster.
- Cloud cover in STAC metadata applies to the satellite product/tile and is not
  a local cloud measurement over Männedorf. Later processing must use SCL or
  another pixel-level quality mask.

## Verification

- Unit tests: 3 passed
- Static checks: passed
- Live official-data workflow: passed
- Python used for verification: 3.12.13

## Source access verified

- Copernicus STAC root: `https://stac.dataspace.copernicus.eu/v1`
- Sentinel-2 L2A collection:
  `https://stac.dataspace.copernicus.eu/v1/collections/sentinel-2-l2a`
- swisstopo download:
  `https://data.geo.admin.ch/ch.swisstopo.swissboundaries3d/swissboundaries3d_2026-01/swissboundaries3d_2026-01_2056_5728.gpkg.zip`
