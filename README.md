# Swiss Earth Insights

Technical learning project for the **Municipal Construction Activity Explorer**.
The first study area is the settlement area of Männedorf (ZH), observed from
2016–2026. The eventual MVP prioritises a map of visible surface changes and
adds an annual time series. This repository currently implements only
**Experiment 1**: prepare the municipality/AOI, query real Sentinel-2 L2A
metadata, and visualise one real acquisition.

## What Experiment 1 does

1. downloads the official 2026 `swissBOUNDARIES3D` GeoPackage from swisstopo;
2. extracts the municipality polygon named `Männedorf`;
3. creates a documented provisional settlement-area AOI;
4. queries the public Copernicus Data Space STAC API;
5. writes a CSV metadata overview and the selected STAC item JSON;
6. downloads the selected item's official quicklook and creates a map showing
   its footprint, Männedorf and the provisional AOI.

The quicklook is a real Sentinel-2 acquisition but is only an overview image.
Spectral measurement and change detection are deliberately out of scope.

## Requirements

- Python 3.12
- internet access for the live run
- about 100 MB free disk space

## Start

```bash
cd swiss-earth-insights
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
swiss-earth-insights experiment-1
pytest
```

If `python3.12` is not installed, create the environment with a compatible
Python 3.12 interpreter (for example through pyenv or Homebrew). Python 3.13 is
not the declared project runtime.

## Useful commands

```bash
swiss-earth-insights experiment-1 --start 2025-06-01 --end 2025-09-30
swiss-earth-insights experiment-1 --max-cloud-cover 20 --limit 25
pytest -q
```

Generated files are written below `data/` and `outputs/` and are ignored by
Git. A successful run creates:

- `data/reference/maennedorf_municipality.geojson`
- `data/reference/maennedorf_settlement_aoi_provisional.geojson`
- `data/interim/sentinel_2_catalog.csv`
- `data/interim/selected_item.json`
- `outputs/maps/experiment_1_real_acquisition.png`
- `outputs/tables/experiment_1_summary.json`

## Configuration

Defaults live in `src/swiss_earth_insights/config.py`. Command-line flags can
override the time window, cloud-cover threshold and result limit. No account
or secret is needed for the public STAC catalogue and quicklook.

## Important limitation

The provisional AOI is **not an official settlement-zone boundary**. It is a
reproducible inner buffer of the municipality polygon and is intended only to
unblock Experiment 1. It does not reliably exclude lake, forest or agriculture.
Before construction-activity analysis,
it must be replaced with an official building-zone/settlement dataset from the
Canton of Zurich or a validated mask derived from authoritative features.

See [Technical Spike](docs/technical-spike.md) and
[Experiment 1 results](docs/experiment-1-results.md).

## Experiment 1.5

Experiment 1.5 adds the data-readiness pipeline needed before summer
composites:

- official Canton of Zurich building zones via WFS;
- two validation addresses via the federal `geo.admin.ch` SearchServer;
- real L2A reflectance and SCL data via the official Copernicus Data Space
  Sentinel Hub Process API;
- SCL quality masking, RGB, NDVI and georeferenced GeoTIFF outputs.

The measurement API requires a free Copernicus Data Space account and a
personal OAuth client. Put its values in the environment, never in Git:

```bash
export CDSE_CLIENT_ID="..."
export CDSE_CLIENT_SECRET="..."
swiss-earth-insights experiment-1-5
```

The live run is currently blocked until those personal credentials are
provided. See [Experiment 1.5 results](docs/experiment-1.5-results.md).
