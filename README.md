# Weather Explorer v0.2
Run `pip install -r requirements.txt` then `streamlit run app.py`.
For Streamlit Community Cloud, replace all five source files in the existing repository root and deploy app.py on main.

New: continuous bilinear precipitation raster, adjustable opacity, adaptive 5–11 samples per axis, click-to-select point forecast. Map coverage is a square half-width. Map values are interpolated samples, not native model cells. Graphs request a separate point forecast. UTC times; precipitation is liquid equivalent. Open-Meteo noncommercial API limits apply; larger grids use more quota. Automatic model selection may vary spatially. No WeatherNext integration yet. Live API/browser behavior requires deployment testing.

## v0.3
Selectable total precipitation, rainfall (rain + showers), and snowfall layers; cumulative snowfall and freezing-level charts; optional point elevation in meters; street, light and topographic basemaps; transparent zero precipitation. Elevation override affects point graphs only. Optional fields may be missing for some models; missing values are not treated as zero. Snowfall is estimated fresh snow depth. Live API and browser testing remain necessary.

## v0.4
Optional point-only ensemble forecasts (ECMWF IFS or NOAA GEFS). Enable uncertainty after loading the regular forecast. Bands use complete member trajectories over the selected window; accumulation precedes percentile calculation. Wind bands represent sustained wind only. Event probabilities are uncalibrated member fractions. Missing ensemble fields or failed requests leave deterministic graphs intact. Ensemble data are cached for one hour. API compatibility and browser behavior require deployment testing.


## v0.4.1
Scroll mode defaults to locked plots and map; unlock for interactions. Daily snowfall uses successive 24-hour UTC forecast windows, with member-wise totals and 10th/90th percentile error bars. No extra API calls. Browser testing pending.


## v0.4.3
Four fixed-coordinate favorite buttons above search. Selecting a favorite bypasses geocoding, resets the graph point and map, and preserves forecast settings. Elevation override remains user-controlled.

### v0.4.3
Imperial default; automatic hourly temperature heuristic (5–20:1), provider 7:1 or custom 5–30:1. Adjusts provider snowfall only, preserving phase. Ensemble temperature matched by member ID before accumulation. Regional requests add temperature (one extra variable per sample); no extra request when changing ratios. Density uncertainty is not included in ensemble intervals. Automatic is a heuristic, not a validated physical model.
