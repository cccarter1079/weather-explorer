"""Point-only ensemble forecasts; never substitute missing members with zeros."""
import re
import numpy as np
import pandas as pd
from weather import get_json
FIELDS = ['precipitation','temperature_2m','wind_speed_10m','wind_gusts_10m','snowfall','freezing_level_height']
MODELS = {'ECMWF IFS ensemble':'ecmwf_ifs025_ensemble','NOAA GEFS':'ncep_gefs_seamless'}

def summarize(hourly,start,days):
    times=pd.DatetimeIndex(pd.to_datetime(hourly['time'],utc=True))
    expected=pd.date_range(pd.Timestamp(start)+pd.Timedelta(hours=1),periods=24*days,freq='h')
    out={}
    for field in FIELDS:
        keys=[k for k in hourly if re.fullmatch(re.escape(field)+r'_member\d+',k)]
        if field in hourly and not any(re.fullmatch(re.escape(field)+r'_member0+',k) for k in keys): keys.append(field)
        members=[]; member_ids=[]
        for k in keys:
            v=pd.Series(hourly[k],index=times,dtype=float).reindex(expected).to_numpy()
            if np.isfinite(v).all():
                members.append(v); member_ids.append(int(k.rsplit('_member',1)[1]) if '_member' in k else 0)
        if len(members)<10: continue
        a=np.array(members)
        if field in ('precipitation','snowfall'): a=np.cumsum(a,axis=1)
        out[field]={'time':expected,'q':np.percentile(a,[10,25,50,75,90],axis=0),'count':len(a),'members':a,'ids':member_ids}
    return out

def fetch(lat,lon,days,model,start,elevation=None):
    params=dict(latitude=lat,longitude=lon,models=MODELS[model],hourly=','.join(FIELDS),timezone='GMT',forecast_days=days+1,temporal_resolution='hourly',wind_speed_unit='kmh',temperature_unit='celsius',precipitation_unit='mm')
    if elevation is not None: params['elevation']=elevation
    result=get_json('https://ensemble-api.open-meteo.com/v1/ensemble',params)
    return summarize(result['hourly'],start,days)


def daily_snow(cumulative,days):
    """Difference each member at 24-hour boundaries before taking quantiles."""
    a=np.asarray(cumulative,dtype=float)
    if a.ndim!=2 or a.shape[1]!=24*days or not np.isfinite(a).all():
        raise ValueError('Incomplete daily snowfall trajectories')
    endpoints=a[:,23::24]
    totals=np.diff(np.column_stack([np.zeros(len(a)),endpoints]),axis=1)
    return np.percentile(totals,[10,50,90],axis=0)


def adjusted_summary(ens,ratio):
    from snow import adjust_snow
    out=dict(ens)
    if 'snowfall' not in out: return out
    e=out.pop('snowfall')
    a=np.diff(np.column_stack([np.zeros(len(e['members'])),e['members']]),axis=1)
    ids=e['ids']
    if ratio is None:
        t=out.get('temperature_2m')
        if t is None: return out
        lookup={k:i for i,k in enumerate(t['ids'])}
        ix=[i for i,k in enumerate(ids) if k in lookup]
        if len(ix)<10: return out
        a=adjust_snow(a[ix],t['members'][[lookup[ids[i]] for i in ix]])
        ids=[ids[i] for i in ix]
    else: a=adjust_snow(a,ratio=ratio)
    a=np.cumsum(a,axis=1)
    out['snowfall']={**e,'members':a,'ids':ids,'count':len(ids),'q':np.percentile(a,[10,25,50,75,90],axis=0)}
    return out
