# Technical spike v0.2

## Goal

Determine whether larger construction-related surface changes in Männedorf's
settlement area can ultimately be detected, localised, quantified and trended
with free Sentinel-2 L2A data.

## Authoritative sources

- Copernicus Data Space STAC API:
  `https://stac.dataspace.copernicus.eu/v1`
- Collection: `sentinel-2-l2a`
- swisstopo `swissBOUNDARIES3D` 2026 GeoPackage in LV95 (EPSG:2056)

The current CDSE documentation marks its older STAC endpoint as deprecated.
The code therefore uses the `/v1` endpoint. Catalogue search is public.
Individual science-band assets advertise authenticated OIDC/S3 access, while
the catalogue quicklook used by Experiment 1 is publicly downloadable.

## Experiment sequence

1. AOI, STAC catalogue, metadata and real-acquisition quicklook
2. comparable summer composites for 2017–2020
3. Leisibüelstrasse historical signal
4. Im Hänsi current signal
5. municipality-wide clusters
6. 2016–2026 time series

Step 1 is complete. Experiment 1.5 implements the single-acquisition
measurement pipeline required to de-risk step 2; its live CDSE call requires a
personal OAuth client.

## Experiment 1 method

1. Download and unzip the official boundary package.
2. Find the polygon layer containing municipality attributes.
3. select `NAME == "Männedorf"` (with tolerant field matching).
4. export the polygon as GeoJSON in EPSG:4326.
5. create a provisional AOI by buffering inward in EPSG:2056.
6. query Sentinel-2 L2A for the polygon bounding box and configured dates.
7. filter candidates by actual geometric intersection with the municipality.
8. rank by cloud cover and recency, export a metadata CSV.
9. download the selected official quicklook.
10. visualise the acquisition footprint, municipality and provisional AOI.

## Date choice

The default live query uses 1 June–30 September 2025, a complete summer period
and the likely start year of the current Im Hänsi reference case. Experiment 1
does not infer activity from it.

## AOI assumption

Experiment 1 needs an analysis geometry but does not yet need a scientifically
valid settlement mask. The provisional AOI is an inward buffer, chosen solely
to exercise the processing contract. It excludes municipal edges but does not
reliably remove lake, forest or agriculture. It must not be used for trend or
construction claims.

The next data-design task is to select and validate an authoritative Canton of
Zurich building-zone/settlement layer or construct a documented mask from
authoritative building and sealed-surface features.

## Experiment 1.5 data decisions

The authoritative analysis mask is the Canton of Zurich dataset **Bauzonen in
den Gemeinden (66.2)**, published by the Amt für Raumentwicklung through the
public OGD ZH WFS:

- service: `https://maps.zh.ch/wfs/OGDZHWFS`
- layer: `ms:ogd-0066_giszhpub_bauzone_f`
- geometry: polygon/multipolygon
- CRS: EPSG:2056 (LV95)
- data date: 31 December 2024
- update frequency: annual
- licence: Zurich OGD; unrestricted commercial and non-commercial reuse,
  with source attribution recommended
- metadata: `https://geolion.zh.ch/geodatensatz/265`

This official mask replaces the inward buffer for analysis. The inward buffer
remains only as an Experiment 1 artefact.

The two validation addresses use the federal `geo.admin.ch` SearchServer and
the official building-address register results. Queries, feature identifiers,
coordinates and access timestamps are written to provenance JSON.

## Later spectral method (not implemented)

Summer composites would use B02, B03, B04, B08, B11, B12 and SCL; invalid,
cloud, cloud-shadow, cirrus and snow pixels would be masked. Candidate signals
include NDVI decrease, BSI/NDBI increase, multiband distance, temporal
persistence and a minimum coherent area. Thresholds must be calibrated against
reference sites rather than invented in advance.

## Reference cases

- Leisibüelstrasse 121–135: compare 2017/2018/2019/2020
- Im Hänsi 1 north-west of Chäsrain: compare 2023/2024/2025/2026 where complete

## Stop/adapt criteria

Adapt the approach if 10 m data cannot show the reference sites, seasonal
effects dominate, cloud-free samples are insufficient, or false positives
prevent interpretation. Candidate adaptations include official ancillary
data, Sentinel-1, SWISSIMAGE RS or higher-resolution imagery.
