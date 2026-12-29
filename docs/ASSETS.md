# Assets and borrowed code

Every borrowed item gets a row before it is used. Personal use only, unless a row says otherwise.

| ID | Item | Source and URL | Licence | Where used | Notes |
|---|---|---|---|---|---|
| — | Godot Engine 4.4.1 | godotengine.org | MIT | engine (not in repo) | Downloaded by tools/doctor.sh and the CI workflow |
| — | OpenStreetMap data | openstreetmap.org (via Geofabrik extracts) | ODbL 1.0 | data pipeline | Attribution required on any public use |
| — | USGS 3DEP elevation (DEM GeoTIFF, `usgs_dem`) | prd-tnm.s3.amazonaws.com (USGS 3D Elevation Program) | public domain (US Government work) | data pipeline (step 5.2.2) | Attribution: "USGS 3D Elevation Program (3DEP)". Downloaded only on the data-pilot runner |
| — | rasterio, numpy (runner-only, D-044) | pypi.org | BSD-3-Clause (rasterio), BSD-3-Clause (numpy) | data pipeline: `tools/terrain/extract_dem.py` on the data-pilot runner | Installed by `.github/workflows/data-pilot.yml`; never imported by the stdlib-only tools/tests except the skippable GeoTIFF test |

No rows yet for assets in the project. Add one before the first use.
