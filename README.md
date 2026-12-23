# Weather Explorer v0.1

Python 3.11+ recommended. Install dependencies and launch:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For Streamlit Community Cloud, upload these files to a GitHub repository, create an app at https://share.streamlit.io/ and select app.py as the entrypoint. No API key is required for eligible noncommercial Open-Meteo use; check provider terms and limits before public or commercial deployment.

The map is a 7×7 regional sampling grid with colored markers, not a native raster. Radius means approximate square half-width. Each forecast requests 50 locations, cached for 30 minutes. API usage may be counted per location and forecast length. All times UTC. Forecast begins at the current UTC hour; hourly precipitation is summed over the following 24×days hours. Missing values cause a visible error instead of invented data. Model availability and forecast length depend on the provider. No ensemble or WeatherNext integration yet. Model initialization timestamps are not available through this adapter. Map selection is not interactive in this release. Live API and browser testing are still required.
