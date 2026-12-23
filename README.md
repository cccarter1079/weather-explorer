# Weather Explorer v0.2
Run `pip install -r requirements.txt` then `streamlit run app.py`.
For Streamlit Community Cloud, replace all five source files in the existing repository root and deploy app.py on main.

New: continuous bilinear precipitation raster, adjustable opacity, adaptive 5–11 samples per axis, click-to-select point forecast. Map coverage is a square half-width. Map values are interpolated samples, not native model cells. Graphs request a separate point forecast. UTC times; precipitation is liquid equivalent. Open-Meteo noncommercial API limits apply; larger grids use more quota. Automatic model selection may vary spatially. No WeatherNext integration yet. Live API/browser behavior requires deployment testing.
