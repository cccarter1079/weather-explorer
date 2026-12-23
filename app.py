import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from weather import geocode, grid, forecast

st.set_page_config(page_title='Weather Explorer',page_icon='🌦️',layout='wide')
st.title('Weather Explorer')
st.caption('v0.1 · Open-Meteo · Global forecast dashboard')
@st.cache_data(ttl=86400)
def search(q): return geocode(q)
@st.cache_data(ttl=1800,show_spinner=False)
def load(points,days,model,start): return forecast(points,days,model,start)
with st.form('search'):
    query=st.text_input('Location or latitude, longitude','Niseko, Japan')
    submitted=st.form_submit_button('Find location')
if submitted or 'places' not in st.session_state:
    try:
        places=search(query.strip())
        if not places and ',' in query: places=search(query.split(',')[0].strip())
        st.session_state.places=places
    except Exception as e: st.error(f'Location search failed: {e}'); st.stop()
places=st.session_state.places
if not places: st.warning('No locations found. Try coordinates or a shorter place name.'); st.stop()
def label(p): return ', '.join(str(p[k]) for k in ['name','admin1','country'] if p.get(k))
p=st.selectbox('Select location',places,format_func=label)
a,b,c=st.columns(3)
days=a.radio('Forecast duration',[1,3,7,14],index=2,horizontal=True)
radius=b.select_slider('Map half-width (km)',[25,50,100,250,500],value=100)
units=c.radio('Units',['Metric','Imperial'],horizontal=True)
model=st.selectbox('Forecast model',['best_match','ecmwf_ifs025','gfs_seamless'],format_func=lambda x:{'best_match':'Automatic (provider selection)','ecmwf_ifs025':'ECMWF IFS','gfs_seamless':'GFS'}[x])
lat,lon=p['latitude'],p['longitude']
start=pd.Timestamp.now(tz='UTC').floor('h')
points=grid(lat,lon,radius)
try:
    with st.spinner('Retrieving regional and point forecasts…'):
        frames=load(tuple([(lat,lon)]+points),days,model,start.isoformat())
except Exception as e: st.error(f'Forecast unavailable: {e}'); st.stop()
df=frames[0].copy(); imperial=units=='Imperial'; pc=1/25.4 if imperial else 1; wc=.621371 if imperial else 1
pu='in' if imperial else 'mm'; tu='°F' if imperial else '°C'; wu='mph' if imperial else 'km/h'
df['temperature']=df.temperature_2m*1.8+32 if imperial else df.temperature_2m
m1,m2,m3=st.columns(3)
m1.metric('Total precipitation',f'{df.cumulative.iloc[-1]*pc:.1f} {pu}')
m2.metric('Temperature range',f'{df.temperature.min():.0f} to {df.temperature.max():.0f} {tu}')
m3.metric('Peak gust',f'{df.wind_gusts_10m.max()*wc:.0f} {wu}')
st.subheader('Accumulated precipitation map')
# Render individual sampled grid cells, not a kernel density map of rainfall events.
fig=go.Figure(); totals=[f.cumulative.iloc[-1]*pc for f in frames[1:]]
fig.add_trace(go.Scattermap(lat=[x[0] for x in points],lon=[x[1] for x in points],mode='markers',marker=dict(size=24,color=totals,colorscale='Viridis',cmin=0,cmax=max(max(totals),.01),showscale=True,colorbar=dict(title=pu),opacity=.85),text=[f'{v:.2f} {pu}' for v in totals],hovertemplate='%{text}<extra></extra>',name='Sampled precipitation'))
fig.add_trace(go.Scattermap(lat=[lat],lon=[lon],mode='markers',marker=dict(size=11,color='red'),name='Selected location'))
fig.update_layout(map=dict(style='open-street-map',center=dict(lat=lat,lon=lon),zoom=max(1, min(11, 8-np.log2(radius/25)))),height=460,margin=dict(l=0,r=0,t=0,b=0),showlegend=False)
st.plotly_chart(fig,use_container_width=True)
st.caption('Regional color-coded samples (7 × 7); not a continuous native-resolution raster. Red marker = graph location. Map © OpenStreetMap contributors.')
def chart(title, series, unit, zero=False):
    fig=go.Figure()
    for name,values,color,dash in series:
        times=df.time; vals=values
        if zero: times=pd.concat([pd.Series([start]),times],ignore_index=True); vals=np.r_[0,values]
        fig.add_trace(go.Scatter(x=times,y=vals,name=name,line=dict(color=color,dash=dash),hovertemplate='%{y:.2f} '+unit+'<extra>%{fullData.name}</extra>'))
    fig.update_layout(height=270,margin=dict(l=10,r=10,t=10,b=10),yaxis_title=unit,xaxis_title='Time (UTC)',hovermode='x unified',legend=dict(orientation='h'))
    st.subheader(title); st.plotly_chart(fig,use_container_width=True)
chart('Cumulative precipitation',[('Precipitation',df.cumulative*pc,'#3182bd','solid')],pu,True)
chart('Temperature',[('Temperature',df.temperature,'#d97732','solid')],tu)
chart('Wind speed and gusts',[('Sustained',df.wind_speed_10m*wc,'#168c81','solid'),('Gusts',df.wind_gusts_10m*wc,'#168c81','dash')],wu)
st.caption(f'Forecast window: {start:%Y-%m-%d %H:%M} UTC to {start+pd.Timedelta(days=days):%Y-%m-%d %H:%M} UTC. Provider model initialization time is not exposed here. Precipitation is liquid equivalent; wind at 10 m, temperature at 2 m. Not a substitute for official warnings.')
st.markdown('Weather data: [Open-Meteo](https://open-meteo.com/)')
