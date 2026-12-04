# North Pacific Ocean Conditions - SST Map

This repository publishes an interactive web map of the North Pacific showing ocean conditions, namely Sea Surface Temperatures (SST), with data sourced from NOAA's Coral Reef Watch (CRW) program.

- **Layers** 
- **Click anywhere on the data** to get the value, the latitude/longitude of that pixel, and the data date.
- **Self-updating:** each day the newest data is downloaded, clipped to the North Pacific, and replaces the previously published copy so that nothing accumulates in the repository.
- **Failure-tolerant:** the map only reads files stored in this repository's own website, never NOAA or PacIOOS directly. If a data server is down, the job stops and the map keeps showing the last successfully downloaded datasets.
- **Out-of-date warning:** if the newest data is more than 5 days old, a warning message will appear to the user.

Live page: `https://ninapenina.github.io/BECI_SST-viewer/`


## Credits
- Datasets used: Sea Surface Temperature (SST), Sea Surface Temperature Anomaly (SSTA), Degree Heating Weeks (DHW), and Coral Bleaching HotSpots. Source: NOAA Coral Reef Watch (CRW) CoralTemp v3.1, global 5 km (0.05°), daily.
- Basemap: Esri's public ocean tile service.
