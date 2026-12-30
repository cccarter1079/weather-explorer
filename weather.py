"""Open-Meteo adapter. All internal values use SI weather units and UTC."""
import requests
import numpy as np
import pandas as pd

CORE = 'precipitation,temperature_2m,wind_speed_10m,wind_gusts_10m'
FIELDS = CORE + ',rain,showers,snowfall,freezing_level_height'

def get_json(url, params):
    r = requests.get(url, params=params, timeout=60)
    if r.status_code == 429:
        raise RuntimeError("Weather provider rate limit reached. Please try again later; repeated refreshes may prolong the issue.")
    r.raise_for_status()
    return r.json()

def geocode(query):
    try:
        lat, lon = map(float, query.split(','))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError('Coordinates outside valid range')
        return [{'name': f'{lat:.4f}, {lon:.4f}', 'latitude':lat,'longitude':lon}]
    except ValueError:
        pass
    return get_json('https://geocoding-api.open-meteo.com/v1/search', {'name':query,'count':8,'language':'en','format':'json'}).get('results',[])

def grid(lat, lon, radius, n=7):
    # Square sampling extent, with radius interpreted as half-width in km.
    dy=radius/111.2
    dx=radius/(111.2*max(0.05,np.cos(np.radians(lat))))
    ys=np.linspace(max(-89.9,lat-dy),min(89.9,lat+dy),n)
    xs=np.linspace(lon-dx,lon+dx,n)
    return [(float(y),float((x+180)%360-180)) for y in ys for x in xs]

def forecast(points, days, model='best_match', start=None, elevation=None, regional=False):
    if len(points)>49:
        return [f for i in range(0,len(points),49) for f in forecast(points[i:i+49],days,model,start,elevation,regional)]
    start=pd.Timestamp.now(tz='UTC').floor('h') if start is None else pd.Timestamp(start)
    end=start+pd.Timedelta(hours=24*days)
    params={'latitude':','.join(f'{p[0]:.5f}' for p in points),'longitude':','.join(f'{p[1]:.5f}' for p in points),'hourly':('precipitation,rain,showers,snowfall,temperature_2m' if regional else FIELDS),'timezone':'GMT','forecast_days':min(16,days+1),'models':model,'wind_speed_unit':'kmh','temperature_unit':'celsius','precipitation_unit':'mm'}
    if elevation is not None: params['elevation']=elevation
    result=get_json('https://api.open-meteo.com/v1/forecast',params)
    if isinstance(result,dict): result=[result]
    if len(result)!=len(points): raise ValueError('Unexpected number of forecast locations')
    frames=[]
    for item in result:
        df=pd.DataFrame(item['hourly']); df['time']=pd.to_datetime(df['time'],utc=True)
        # Hourly precipitation is the preceding-hour sum; exclude the starting timestamp.
        df=df[(df.time>start)&(df.time<=end)].copy()
        if len(df)!=24*days or df[(['precipitation'] if regional else CORE.split(','))].isna().any().any():
            raise ValueError('Provider returned incomplete forecast; try another model or shorter duration.')
        for field in FIELDS.split(','):
            if field not in df: df[field]=np.nan
        df['rain_total']=df.rain+df.showers
        df['cumulative_snow']=df.snowfall.cumsum(skipna=False)
        df['cumulative']=df.precipitation.cumsum()
        frames.append(df)
    return frames
