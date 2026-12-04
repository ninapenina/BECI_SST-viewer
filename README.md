# North Pacific Ocean Conditions - SST Map

This repository publishes an interactive web map of the North Pacific showing ocean conditions, namely Sea Surface Temperatures (SST), with data sourced from NOAA's Coral Reef Watch (CRW) program.

- **Map Interactions:** Click anywhere on the data to get the value, the latitude/longitude of that pixel, and the data date.
- **Self-updating:** each day the newest data is downloaded, clipped to the North Pacific, and replaces the previously published copy so that nothing accumulates in the repository. 
- **Out-of-date warning:** if the newest data is more than 5 days old, a warning message will appear to the user.

Live page: `https://ninapenina.github.io/BECI_SST-viewer/`


## Credits
- Datasets used: Sea Surface Temperature (SST), Sea Surface Temperature Anomaly (SSTA), Degree Heating Weeks (DHW), and Coral Bleaching HotSpots. Source: NOAA Coral Reef Watch (CRW) CoralTemp v3.1, global 5 km (0.05°), daily.
- Basemap: Esri's public ocean tile service.
