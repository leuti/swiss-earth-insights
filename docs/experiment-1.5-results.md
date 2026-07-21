# Experiment 1.5 results

Status: **complete — real Sentinel-2 measurement raster produced on
21 July 2026**.

## What is complete

- The misleading README statement that the inward buffer was clipped to land
  has been corrected.
- The official Canton of Zurich building-zone WFS was accessed successfully.
- Three building-zone features intersecting Männedorf were exported in
  EPSG:2056.
- Both validation addresses were resolved reproducibly through the federal
  `geo.admin.ch` SearchServer:
  - Leisibüelstrasse 121: 8.6838703156 E, 47.2605438232 N,
    feature `210216317_0`
  - Im Hänsi 1: 8.7072515488 E, 47.2555618286 N,
    feature `210251922_0`
- A measurement pipeline is implemented for B02, B03, B04, B08, B11, B12 and
  SCL through the official Copernicus Data Space Sentinel Hub Process API.
- It requests bands from Sentinel Hub in UTM zone 32N (EPSG:32632), the only
  CRS family Sentinel Hub supports that covers Männedorf, uses bilinear
  resampling for reflectance and nearest-neighbour resampling for SCL, then
  reprojects the result to EPSG:2056 at 10 m to align with the building-zone
  reference data. It clips to the official building zones, applies
  pixel-level SCL masking, calculates NDVI from B08 and B04, and writes
  georeferenced GeoTIFFs and a static verification map.
- Unit tests cover SCL classes, NDVI edge cases, raster clipping and metadata
  preservation, and mocked network clients.
- A real measurement raster was produced from Sentinel-2 scene
  `S2B_MSIL2A_20250808T101559_N0511_R065_T32TMT_20250808T142623`
  (sensing time 2025-08-08T10:15:59Z): 264×244 px at 10 m in EPSG:2056,
  100% valid pixels within the building zones (no cloud/shadow/snow masking
  triggered for this date), SCL classes vegetation (17,393), not_vegetated
  (4,840) and water (48) px.

## Authoritative building-zone source

- Dataset: Bauzonen in den Gemeinden (66.2)
- Publisher: Kanton Zürich, Amt für Raumentwicklung
- Metadata: `https://geolion.zh.ch/geodatensatz/265`
- WFS: `https://maps.zh.ch/wfs/OGDZHWFS`
- Layer: `ms:ogd-0066_giszhpub_bauzone_f`
- Data date: 31 December 2024
- Update: annual
- Geometry: polygon and multipolygon
- CRS: CH1903+ / LV95, EPSG:2056
- Licence: Kanton Zürich Open Government Data. Commercial and non-commercial
  reuse is unrestricted; source attribution is recommended.

## Bugs found and fixed to unblock the run

Two issues in the implementation, not in the CDSE service, blocked the run
after personal OAuth credentials had been supplied:

1. **`.env` was never loaded.** The CLI only read real process environment
   variables via `os.environ`, so values placed in a local `.env` file were
   invisible to it and the run failed at the credentials check with the same
   "CDSE_CLIENT_ID and CDSE_CLIENT_SECRET are required" error even with
   correct values on disk. Fixed by calling `load_dotenv()` against the
   project root at CLI start (`src/swiss_earth_insights/cli.py`) and adding
   `python-dotenv` as a dependency.
2. **Sentinel Hub Process API does not support EPSG:2056.** The request asked
   for output directly in Swiss LV95, which the API rejects with
   `400 Bad Request: Unsupported CRS value`. Fixed by requesting bands in
   UTM zone 32N (EPSG:32632, supported by Sentinel Hub and Sentinel-2's
   native tiling CRS) and reprojecting the downloaded GeoTIFFs to EPSG:2056
   locally before clipping (`src/swiss_earth_insights/cdse.py`).

Smallest required user action going forward:

1. Sign in or create a free Copernicus Data Space account.
2. Open the Sentinel Hub dashboard user settings.
3. Create an OAuth client.
4. Set `CDSE_CLIENT_ID` and `CDSE_CLIENT_SECRET` in a local `.env` file
   (ignored by Git; see `.env.example`).
5. Run `swiss-earth-insights experiment-1-5`.

Secrets must not be placed in `.env.example`, documentation, source code,
generated summaries or Git.

## Verification

- Unit tests: 8 passed
- Static checks: passed after implementation
- Official building-zone WFS: passed
- Official federal address geocoding: passed for both references
- CDSE token request with personal OAuth client: passed
- Real measurement raster: produced (see above)

## Readiness decision

The project is **ready for Experiment 2**. A real, georeferenced Sentinel-2
measurement raster (RGB, NDVI, SCL mask) has been produced for Männedorf,
clipped to the official building zones, with quality percentages and the
reference-location overlay verified in `outputs/maps/experiment_1_5_measurements.png`.

## Versioning recommendation

Recommended commit contents:

- source code, tests and project configuration for Experiments 1 and 1.5
- Markdown documentation
- `.gitignore`, `.env.example`, `AGENTS.md`
- `.gitkeep` placeholders only under data and outputs (generated rasters,
  maps and processed data remain ignored)

Recommended commit message:

`feat: establish experiment 1 baseline and experiment 1.5 measurement pipeline`
