# SafeHaven

Flood-response decision support, built around a replay of the **2024 Kosi flood** (Kiratpur and Ghanshyampur blocks, Darbhanga, Bihar).

SafeHaven turns terrain, rainfall, river-gauge and population data into an hourly flood-risk picture. On top of that picture it computes **safe evacuation routes**, **relief-camp sites** and **rescue priorities**, served to a citizen app and a responder console.

> 🚧 **Work in progress.** See [IMPLEMENTATION.md](IMPLEMENTATION.md) for the build plan and [BUILDLOG.md](BUILDLOG.md) for progress.

## Design principles

1. **Code decides, models perceive and talk.** Routes, camp sites and rescue priority are computed deterministically in `engine/`. LLMs handle perception and conversation but never make those decisions.
2. **Every feature has a fallback.** If the model is down, buttons and template text take over. If the network is down, routing runs on-device.
3. **Heavy work offline, light work live.** The geospatial pipeline (geopandas, rasterio, pysheds) precomputes grids and graphs. The API only loads `.npy`, `.json` and `.graphml` files, so the image stays small.

## Architecture

```
pipeline/   offline: zone, DEM/HAND terrain, roads (OSM), buildings, population,
            rainfall, river gauges → precomputed hourly risk grids & route graphs
engine/     risk model, breach spread, flood depth, safe routing, camp siting, rescue priority
llm/        tool-calling assistant with output validators
api/        FastAPI: routes, sites, alerts, reports, rescue, tiles, SMS, snapshots
web/        citizen app + responder console
tests/      engine and validator tests
```

## Running locally

```bash
make env        # conda env for the offline GDAL pipeline
make pipeline   # build data/processed/
make api        # FastAPI on :8000
make test
```
