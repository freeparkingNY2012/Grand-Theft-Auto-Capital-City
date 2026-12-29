# Extract downloads

One row per real download of a file in `config/sources.yaml`. The Arena sandbox
cannot reach the data host (issue #4, `docs/SANDBOX.md`), so every row here was
measured by `.github/workflows/data-pilot.yml` on a GitHub runner and read back
from that run's `data-report-<run>` release body. Geofabrik refreshes the file, so
a new row with a new digest is normal and expected.

`python3 tools/data/check_source.py` fails unless `config/sources.yaml` carries a
digest that appears in this table with the run that measured it.

| data-pilot run | date | file | bytes | sha256 | read from |
|---|---|---|---|---|---|
| 52598055001 | 2026-12-29 | district-of-columbia-latest.osm.pbf | 21155355 bytes | d20944f7d3f527820ebfa27dc4f0d4b7add78487d4bdc2d29698c0efb8a508d6 | release `data-report-5` body |
| 52601137375 | 2026-12-29 | district-of-columbia-latest.osm.pbf | 21155355 bytes | d20944f7d3f527820ebfa27dc4f0d4b7add78487d4bdc2d29698c0efb8a508d6 | release `data-report-17` body (workflow run 52601137375 on head 3be7c5d, all pipeline steps PASS; same digest as run 52598055001, hence same size) |
| 52600902620 | 2026-12-29 | district-of-columbia-latest.osm.pbf | 21155355 bytes | d20944f7d3f527820ebfa27dc4f0d4b7add78487d4bdc2d29698c0efb8a508d6 | release `data-report-15` body (same digest: Geofabrik had not refreshed the file between runs) |
