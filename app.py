import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from weather import geocode, grid, forecast
from heatmap import raster
from snow import adjust_snow
from ensemble import fetch as fetch_ensemble, MODELS as ENSEMBLE_MODELS
import folium
from streamlit_folium import st_folium

st.set_page_config(page_title='Weather Explorer',page_icon='🌦️',layout='wide')
st.title('Weather Explorer')
st.caption('v0.4.3 · Open-Meteo · Global forecast dashboard')
@st.cache_data(ttl=86400)
def search(q): return geocode(q)
@st.cache_data(ttl=3600,show_spinner=False)
def load(points,days,model,start,elevation=None,regional=False): return forecast(points,days,model,start,elevation,regional)
FAVORITES = [
    ('Niseko Annupuri summit', 42.87042, 140.66294),
    ('Donner summit', 39.31745, -120.32957),
    ('Northstar summit', 39.24111, -120.14017),
    ('Heavenly summit', 38.92296, -119.89762),
]
def choose_favorite(name, lat, lon):
    st.session_state.places = [dict(name=name, latitude=lat, longitude=lon)]
    st.session_state.location_query = f'{lat:.5f}, {lon:.5f}'
    st.session_state.pop('location_choice', None)
    st.session_state.pop('region_key', None)
    st.session_state.graph_point = (lat, lon)
    st.session_state.last_click = None
    st.session_state.map_revision = st.session_state.get('map_revision', 0) + 1
st.subheader('Favorite locations')
for i in range(0, len(FAVORITES), 2):
    for col, (name, lat, lon) in zip(st.columns(2), FAVORITES[i:i+2]):
        col.button(name, key=f'favorite_{i}_{name}', on_click=choose_favorite,
                   args=(name, lat, lon), use_container_width=True)
with st.form('search'):
    query=st.text_input('Location or latitude, longitude', 'Niseko, Japan', key='location_query')
    submitted=st.form_submit_button('Find location')
if submitted or 'places' not in st.session_state:
    try:
        places=search(query.strip())
        if not places and ',' in query: places=search(query.split(',')[0].strip())
        st.session_state.places=places
        st.session_state.pop('location_choice', None)
    except Exception as e: st.error(f'Location search failed: {e}'); st.stop()
places=st.session_state.places
if not places: st.warning('No locations found. Try coordinates or a shorter place name.'); st.stop()
def label(p): return ', '.join(str(p[k]) for k in ['name','admin1','country'] if p.get(k))
p=st.selectbox('Select location',places,format_func=label,key='location_choice')
a,b,c=st.columns(3)
days=a.radio('Forecast duration',[1,3,7,14],index=2,horizontal=True)
radius=b.select_slider('Map half-width (km)',[25,50,100,250,500],value=100)
units=c.radio('Units',['Metric','Imperial'],index=1,horizontal=True)
model=st.selectbox('Forecast model',['best_match','ecmwf_ifs025','gfs_seamless'],format_func=lambda x:{'best_match':'Automatic (provider selection)','ecmwf_ifs025':'ECMWF IFS','gfs_seamless':'GFS'}[x])
snow_method=st.selectbox('Snowfall estimation',['Automatic (temperature-based)','Provider default (7:1)','Custom ratio'])
ratio=None if snow_method.startswith('Automatic') else (7 if snow_method.startswith('Provider') else st.slider('Snow-to-liquid ratio (to 1)',5,30,15))
st.caption('Automatic uses a heuristic 5–20:1 ratio based on hourly surface temperature; not a calibrated snow-density forecast. All methods preserve provider precipitation phase.')
lat,lon=p['latitude'],p['longitude']
key=(lat,lon,radius,days,model)
if st.session_state.get('region_key') != key:
    st.session_state.region_key=key
    st.session_state.graph_point=(lat,lon)
    st.session_state.last_click=None
    st.session_state.start=pd.Timestamp.now(tz='UTC').floor('h').isoformat()
start=pd.Timestamp(st.session_state.start)
if pd.Timestamp.now(tz='UTC').floor('h') > start:
    start=pd.Timestamp.now(tz='UTC').floor('h')
    st.session_state.start=start.isoformat()
n=5 if radius<=100 else 7
points=grid(lat,lon,radius,n)
# Unwrap longitudes around the map center for antimeridian regions.
xs=np.array([lon+((x[1]-lon+180)%360-180) for x in points[:n]])
ys=np.array([points[i*n][0] for i in range(n)])
try:
    with st.spinner('Retrieving regional forecasts…'):
        frames=load(tuple(points),days,model,start.isoformat(),regional=True)
except Exception as e: st.error(f'Forecast unavailable: {e}'); st.stop()
imperial=units=='Imperial'; pc=1/25.4 if imperial else 1; wc=.621371 if imperial else 1
pu='in' if imperial else 'mm'; tu='°F' if imperial else '°C'; wu='mph' if imperial else 'km/h'
locked=st.toggle('Scroll mode — lock maps and graphs',value=True)
st.caption('Turn off scroll mode to interact with the map and charts.')
st.markdown('Jump to: [Map](#map-section) · [Precipitation](#precipitation-section) · [Temperature](#temperature-section) · [Wind](#wind-section) · [Snowfall](#snow-section) · [Daily snow](#daily-section) · [Freezing level](#freezing-section)')
def anchor(name):
    st.markdown(f'<div id="{name}-section"></div>',unsafe_allow_html=True)
anchor('map')
st.subheader('Accumulated precipitation map')
layer=st.radio('Map layer',['Total precipitation','Rainfall','Snowfall'],horizontal=True)
basemap=st.selectbox('Basemap',['Street (local names)','Light (Latin labels where available)','Topographic'])
opacity=st.slider('Heatmap opacity',0.0,1.0,0.65,0.05)
sc=1/2.54 if imperial else 1
su='in' if imperial else 'cm'
map_unit=su if layer=='Snowfall' else pu
field={'Total precipitation':'precipitation','Rainfall':'rain_total','Snowfall':'snowfall'}[layer]
scale=sc if layer=='Snowfall' else pc
if layer=='Snowfall':
    totals=np.array([np.sum(adjust_snow(f.snowfall,f.temperature_2m,ratio))*scale for f in frames]).reshape(n,n)
else:
    totals=np.array([f[field].sum(min_count=len(f))*scale for f in frames]).reshape(n,n)
if not np.isfinite(totals).all():
    st.warning(f'{layer} unavailable for this model; showing total precipitation instead.')
    totals=np.array([f.cumulative.iloc[-1]*pc for f in frames]).reshape(n,n)
    map_unit=pu
    layer='Total precipitation'
st.caption(f'Map: {layer} · terrain-default elevations')
image,vmax=raster(ys,xs,totals)
m=folium.Map(location=[lat,lon],tiles=None,control_scale=True,zoom_snap=0.25, dragging=not locked, touch_zoom=not locked, scroll_wheel_zoom=False, double_click_zoom=not locked, box_zoom=not locked, keyboard=not locked, zoom_control=not locked)
if basemap=='Topographic':
    folium.TileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',attr='© OpenStreetMap contributors, SRTM | © OpenTopoMap (CC-BY-SA)',max_zoom=17).add_to(m)
else:
    folium.TileLayer('CartoDB positron' if basemap.startswith('Light') else 'OpenStreetMap').add_to(m)
bounds=[[float(ys[0]),float(xs[0])],[float(ys[-1]),float(xs[-1])]]
m.fit_bounds(bounds,padding=(4,4))
folium.raster_layers.ImageOverlay(image=image,bounds=bounds,opacity=opacity,mercator_project=True,interactive=False).add_to(m)
glat,glon=st.session_state.graph_point
folium.CircleMarker([glat,lon+((glon-lon+180)%360-180)],radius=6,color='white',weight=2,fill=True,fill_color='red',fill_opacity=1).add_to(m)
if locked:
    # A static iframe still displays tiles, but cannot capture touch gestures.
    import streamlit.components.v1 as components
    html=m.get_root().render().replace('</head>', '<style>html,body{pointer-events:none;touch-action:pan-y}</style></head>')
    components.html(html,height=420,scrolling=False)
    result=None
else:
    result=st_folium(m,height=420,use_container_width=True,key='map_'+str((key,basemap,st.session_state.get('map_revision',0))),returned_objects=['last_clicked'])
click=result.get('last_clicked') if result else None
if click and click!=st.session_state.last_click:
    st.session_state.last_click=click
    st.session_state.graph_point=(float(click['lat']),float((click['lng']+180)%360-180))
    st.rerun()
colors=['#440154','#3b528b','#21918c','#5ec962','#fde725']
st.markdown(f'<div style="height:12px;background:linear-gradient(to right,{",".join(colors)});border-radius:4px"></div><div style="display:flex;justify-content:space-between;font-size:13px"><span>0 {map_unit}</span><span>{vmax/2:.1f} {map_unit}</span><span>{vmax:.1f} {map_unit}</span></div>',unsafe_allow_html=True)
st.caption(f'{n} × {n} forecast samples; bilinear interpolation for display, not native model resolution. Unlock scroll mode to tap map and update graphs. Map © OpenStreetMap contributors.')
if st.button('Reset graph location'):
    st.session_state.graph_point=(lat,lon)
    st.rerun()
glat,glon=st.session_state.graph_point
st.caption(f'Graph location: {glat:.4f}, {glon:.4f}')
custom=st.checkbox('Specify graph forecast elevation')
elev=st.number_input('Elevation (m above sea level)',min_value=-400,max_value=9000,value=1500,step=100) if custom else None
st.caption('Elevation override applies to point graphs only, not the regional map. Model downscaling is not a summit-specific forecast.')
try:
    with st.spinner('Retrieving selected point forecast…'):
        df=load(((glat,glon),),days,model,start.isoformat(),elev)[0].copy()
except Exception as e: st.error(f'Point forecast unavailable: {e}'); st.stop()
df['snowfall']=adjust_snow(df.snowfall,df.temperature_2m,ratio)
df['cumulative_snow']=df.snowfall.cumsum(skipna=False)
df['temperature']=df.temperature_2m*1.8+32 if imperial else df.temperature_2m
m1,m2,m3=st.columns(3)
m1.metric('Total precipitation',f'{df.cumulative.iloc[-1]*pc:.1f} {pu}')
m2.metric('Temperature range',f'{df.temperature.min():.0f} to {df.temperature.max():.0f} {tu}')
m3.metric('Peak gust',f'{df.wind_gusts_10m.max()*wc:.0f} {wu}')
@st.cache_data(ttl=3600,show_spinner=False)
def load_ensemble(lat,lon,days,model,start,elevation):
    return fetch_ensemble(lat,lon,days,model,start,elevation)
st.subheader('Forecast uncertainty')
ens_model=st.selectbox('Ensemble model',list(ENSEMBLE_MODELS))
show_ens=st.checkbox('Show ensemble uncertainty (additional API usage)',value=False)
ens={}
if show_ens:
    ek=(glat,glon,days,ens_model,start.isoformat(),elev)
    if st.session_state.get('ensemble_failed')==ek and not st.button('Retry ensemble request'):
        st.info('Ensemble request previously failed. Regular forecasts remain available.')
    else:
        try:
            with st.spinner('Retrieving point ensemble…'):
                ens=load_ensemble(*ek)
                from ensemble import adjusted_summary
                ens=adjusted_summary(ens,ratio)
            st.session_state.pop('ensemble_failed',None)
            if not ens: st.info('No complete ensemble series available for this forecast window.')
        except Exception:
            st.session_state.ensemble_failed=ek
            st.warning('Ensemble unavailable or rate-limited. Regular forecasts remain available.')
    st.caption(f'{ens_model}: central 50% and 80% of complete member trajectories; not calibrated confidence intervals. Ensemble and deterministic models may differ.')

def bands(fig,field,scale=1,offset=0,zero=False):
    if field not in ens: return
    e=ens[field]; q=e['q']*scale+offset; t=e['time']
    if zero: t=t.insert(0,start); q=np.column_stack([np.zeros(5),q])
    for lo,hi,alpha,label in [(0,4,.13,'10–90%'),(1,3,.24,'25–75%')]:
        fig.add_trace(go.Scatter(x=t,y=q[lo],mode='lines',line=dict(width=0),showlegend=False,hoverinfo='skip'))
        fig.add_trace(go.Scatter(x=t,y=q[hi],mode='lines',line=dict(width=0),fill='tonexty',fillcolor=f'rgba(49,130,189,{alpha})',name=label,hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=t,y=q[2],name=f'Ensemble median (n={e["count"]})',line=dict(color='#225b9c',width=2)))
def chart(title, series, unit, zero=False, field=None, scale=1, offset=0):
    fig=go.Figure()
    if field: bands(fig,field,scale,offset,zero)
    if show_ens and field not in ens: st.caption(f"{title}: ensemble range unavailable for full window.")
    for name,values,color,dash in series:
        times=df.time; vals=values
        if zero: times=pd.concat([pd.Series([start]),times],ignore_index=True); vals=np.r_[0,values]
        fig.add_trace(go.Scatter(x=times,y=vals,name=name,line=dict(color=color,dash=dash),hovertemplate='%{y:.2f} '+unit+'<extra>%{fullData.name}</extra>'))
    fig.update_layout(height=380,margin=dict(l=10,r=10,t=10,b=105),yaxis_title=unit,xaxis_title=None,hovermode='x unified',legend=dict(orientation='h',y=-0.28),dragmode=False if locked else 'zoom')
    st.subheader(title); st.plotly_chart(fig,use_container_width=True,config={'staticPlot':locked,'scrollZoom':False,'displayModeBar':not locked})
anchor('precipitation')
chart('Cumulative precipitation',[('Precipitation',df.cumulative*pc,'#3182bd','solid')],pu,True,field="precipitation",scale=pc)
anchor('temperature')
chart('Temperature',[('Temperature',df.temperature,'#d97732','solid')],tu,field="temperature_2m",scale=1.8 if imperial else 1,offset=32 if imperial else 0)
anchor('wind')
chart('Wind speed and gusts',[('Sustained',df.wind_speed_10m*wc,'#168c81','solid'),('Gusts',df.wind_gusts_10m*wc,'#168c81','dash')],wu,field="wind_speed_10m",scale=wc)
anchor('snow')
if df.snowfall.notna().all():
    chart('Cumulative snowfall',[('Deterministic snowfall',df.cumulative_snow*sc,'#d97732','dash')],su,True,field="snowfall",scale=sc)
else: st.info('Snowfall unavailable for selected model.')
anchor('daily')
st.subheader('Daily snowfall')
st.caption('Successive 24-hour periods from forecast start (UTC), not calendar days. Error bars show the ensemble 10th–90th percentiles.')
from ensemble import daily_snow
labels=[f'Day {i+1}' for i in range(days)]
fig=go.Figure()
if 'snowfall' in ens:
    q=daily_snow(ens['snowfall']['members'],days)*sc
    fig.add_bar(x=labels,y=q[1],name='Ensemble median',marker_color='#3182bd',error_y=dict(type='data',symmetric=False,array=q[2]-q[1],arrayminus=q[1]-q[0],color='#173c62',thickness=1.5,width=4),customdata=np.column_stack([q[0],q[2]]),hovertemplate='%{x}: %{y:.1f} '+su+'<br>10–90%: %{customdata[0]:.1f}–%{customdata[1]:.1f}<extra></extra>')
if df.snowfall.notna().all():
    totals=df.snowfall.to_numpy().reshape(days,24).sum(axis=1)*sc
    if 'snowfall' in ens:
        fig.add_scatter(x=labels,y=totals,mode='markers',name='Deterministic',marker=dict(color='#d97732',size=8,symbol='diamond'))
    else:
        fig.add_bar(x=labels,y=totals,name='Deterministic',marker_color='#d97732')
if fig.data:
    fig.update_layout(height=360,margin=dict(l=10,r=10,t=10,b=90),yaxis_title=su,legend=dict(orientation='h',y=-0.25),dragmode=False if locked else 'zoom',yaxis=dict(rangemode='tozero'))
    st.plotly_chart(fig,use_container_width=True,config={'staticPlot':locked,'scrollZoom':False,'displayModeBar':not locked})
    if 'snowfall' not in ens: st.caption('Enable ensemble uncertainty for error bars when snowfall members are available.')
else: st.info('Daily snowfall unavailable.')
anchor('freezing')
if df.freezing_level_height.notna().any():
    chart('Freezing level',[('Freezing level',df.freezing_level_height*(3.28084 if imperial else 1),'#7955a3','solid')],'ft' if imperial else 'm',field='freezing_level_height',scale=3.28084 if imperial else 1)
else: st.info('Freezing level unavailable for selected model.')
if ens:
    st.subheader('Ensemble event probabilities')
    for field,label,threshold,scale,unit,reduce in [('snowfall','Total snowfall',12 if imperial else 30,sc,su,'last'),('wind_gusts_10m','Peak gust',40 if imperial else 65,wc,wu,'max'),('precipitation','Total precipitation',1 if imperial else 25,pc,pu,'last')]:
        if field not in ens: continue
        a=ens[field]['members']*scale
        v=a[:,-1] if reduce=='last' else a.max(axis=1)
        cutoff=st.number_input(f'{label} threshold ({unit})',min_value=0.0,value=float(threshold),key='threshold_'+field+'_'+units)
        hits=int((v>cutoff).sum())
        st.write(f'{label} above {cutoff:g} {unit}: **{hits/len(v):.0%}** ({hits}/{len(v)} members)')
    st.caption('Probabilities are raw ensemble member fractions, not calibrated probabilities.')
st.caption('Snowfall is estimated fresh snow depth, not settled snowpack. Ensemble intervals exclude additional snow-density uncertainty. Freezing level is atmospheric height above sea level, not snow line.')
st.caption(f'Forecast window: {start:%Y-%m-%d %H:%M} UTC to {start+pd.Timedelta(days=days):%Y-%m-%d %H:%M} UTC. Provider model initialization time is not exposed here. Precipitation is liquid equivalent; wind at 10 m, temperature at 2 m. Not a substitute for official warnings.')
st.markdown('Weather data: [Open-Meteo](https://open-meteo.com/)')
