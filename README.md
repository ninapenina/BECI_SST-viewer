# North Pacific Sea Surface Temperature Map (NOAA Coral Reef Watch)

## What this repository does
It publishes an interactive web map of the North Pacific that updates itself every day. The map is embedded in an ArcGIS Online (Experience Builder) page with the **Embed** widget.

- **Layers** (one visible at a time): Sea Surface Temperature (SST), SST Anomaly, Degree Heating Weeks (DHW), Coral Bleaching HotSpot. Source: NOAA Coral Reef Watch (CRW) CoralTemp v3.1, global 5 km (0.05°), daily.
- **Click anywhere on the data** to get the value, the latitude/longitude of that pixel, and the data date.
- **Self-updating:** each day a GitHub Actions job downloads the newest data, clips it to the North Pacific, and replaces the published copy. Nothing accumulates in the repository.
- **Failure-tolerant:** the map only reads files stored in this repository's own website, never NOAA or PacIOOS directly. If a data server is down, the job stops and the site keeps showing the last good day.
- **Out-of-date warning:** if the newest data is more than 5 days old, a centred message appears (with an X to close it).

Live page: `https://<github-user>.github.io/<repository-name>/`

## How it works (daily cycle)
1. **Trigger:** `daily-sst.yml` runs at 18:30 and 22:30 UTC (and 03:30 UTC), when you press *Run workflow*, or when `index.html`, `build_data.py`, `vendor/` or the polygon change. CRW processes at midday US Eastern and labels the data with the previous day, so the map normally shows yesterday.
2. **Download:** `build_data.py` asks the PacIOOS ERDDAP server (backup: NOAA CoastWatch ERDDAP, dataset `NOAA_DHW`) for the newest day, limited to the North Pacific, for all four variables.
3. **Check:** if the site already shows that date, it stops. It also refuses to publish if too little data arrives or values fall outside plausible ranges.
4. **Convert:** the data are cut to the polygon, stored as compact compressed grids (`site/data/*.bin.gz`) and a description file (`site/data/meta.json`, holding the date, grid geometry, titles, units and colours).
5. **Publish:** the job deploys `index.html`, `vendor/` and `data/` to GitHub Pages, replacing the previous version.
6. **Display:** `index.html` loads `meta.json` and, when a layer is selected, its grid. It paints the map tiles and answers clicks from the same grid, so the colours, popups and date always agree.

## Files and what each does
| File | Role |
|---|---|
| `index.html` | The map page (browser code). Settings at the top: map centre/zoom, warning threshold and text, basemap. Everything else follows `meta.json`. |
| `build_data.py` | The daily data builder (Python). Holds the **layer list**: variable names, titles, units, colour ranges and colours. Also holds the data sources. |
| `.github/workflows/daily-sst.yml` | The automation: schedule, build, publish. |
| `NPac_MarineExtent.geojson` | The study-area polygon. Data outside it are blank. The grid extent is derived from it automatically. |
| `vendor/leaflet/` | Leaflet 1.9.4 (BSD-2 licence), stored here so the map does not depend on an outside code server. Do not edit. |
| `README.md` | This document. |
| *(generated, not in the repository)* `site/data/` | `meta.json` and `sst`, `dhw`, `hs`, `ssta` `.bin.gz` grids. Created fresh on every run and published directly. |

## Common changes
- **Colours, ranges, units, layer titles, adding a variable:** edit `LAYERS` in `build_data.py`. The page needs no change. A new variable needs its ERDDAP variable name and a plausible `valid` range.
- **Map centre / zoom, warning threshold (`STALE_DAYS`), warning text, basemap:** top of `index.html`.
- **Study area:** replace `NPac_MarineExtent.geojson` (WGS 84 longitude/latitude polygons; may cross the dateline as pieces split at 180°).
- **Schedule:** the `cron` lines in the workflow (UTC).
- **Force a refresh now:** *Actions > Daily SST update > Run workflow*, set force to `1`.
- **Preview the warning:** add `?teststale` to the page address.

## Monitoring
- *Actions* tab: a green check means the last run was fine. A red X means it failed. The site keeps the previous data, and GitHub normally emails the repository owner.
- Most failures are temporary server outages. Re-run the workflow later.

## Limits and cautions
- GitHub Pages: site up to 1 GB, soft 100 GB/month bandwidth, 10-minute deployment limit. Current use is a few MB per layer.
- GitHub may pause scheduled workflows in public repositories after 60 days without repository activity. The workflow includes a step meant to prevent this, which has not been verified. If the schedule stops, the out-of-date warning will appear; re-enable it in the Actions tab.
- Both ERDDAP servers re-distribute the same PacIOOS-published copy of CRW data, so they are not fully independent. CRW's own NetCDF files (`star.nesdis.noaa.gov/pub/socd/mecb/crw/data/5km/v3.1_op/nc/v1.0/daily/`) could be added as a third source (not implemented; file and variable names unverified).
- The basemap uses Esri's public ocean tile service; check that its terms suit your use or change `BASEMAP`.
- Credit NOAA Coral Reef Watch when using these data. See https://coralreefwatch.noaa.gov/satellite/docs/recommendations_crw_citation.php
