# MVP definition v0.2

## Product

**Municipal Construction Activity Explorer**

Research question:

> How can the spatial and temporal development of visible construction
> activity in Männedorf be measured and communicated using freely available
> satellite data?

## Scope

- Study area: settlement area of Männedorf, Canton of Zurich
- Time horizon: 2016–2026
- Primary output: map of detected, spatially coherent surface changes
- Secondary output: annual/seasonal trend
- Observation only: no comparison with plans, schedules or permits

## Reference locations

1. Leisibüelstrasse 121–135 (odd numbers), likely construction in 2018–2019
2. Im Hänsi 1, north-west of Chäsrain, likely construction start in 2025 and
   still under construction when recorded

## Intended measurements (later MVP phases)

- anomalously changed area
- count, location and size of coherent change clusters
- annual development of visible surface-change activity
- transparent quality/uncertainty measures

The system must initially call detections “possible construction activity”.
Sentinel-2 cannot reliably identify interiors, small conversions, purpose,
cost, exact building count or schedule adherence.

## Experiment 1 boundary

This repository currently proves only data access, AOI preparation, catalogue
search, metadata export and visualisation of one real acquisition.

