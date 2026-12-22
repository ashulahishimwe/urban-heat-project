"""Kigali Heat Atlas | local and hosted Streamlit entry point."""
import secrets
import pandas as pd
import streamlit as st
from kigali_heat import store
from kigali_heat.data import RAW,RESULTS,DISTRICTS,INDICES
from kigali_heat.service import predict,greener,nearest,summary
from kigali_heat.views import point_map,trend

KIGALI_LANDMARKS={
    'Nyabugogo Commercial Hub (Nyarugenge)':(-1.93970,30.04450),
    'Kigali CBD / City Center (Nyarugenge)':(-1.94410,30.06190),
    'Gikondo Industrial Park (Kicukiro)':(-1.97650,30.07620),
    'Kigali International Airport / Kanombe (Kicukiro)':(-1.96860,30.13950),
    'Kimironko Market & Residential (Gasabo)':(-1.93060,30.13060),
    'Kacyiru / Ministerial Zone (Gasabo)':(-1.94120,30.08860),
    'Nyandungu Eco-Park / Wetland (Gasabo)':(-1.95450,30.14150),
}

COOLING_PACKAGES={
    'Custom vegetation slider':None,
    'Street Tree Corridor (+0.08 NDVI)':{'ndvi':0.08,'ndbi':-0.04,'ndwi':0.02,'desc':'Adds shade trees along roads and sidewalks without removing buildings.'},
    'Dense Urban Retrofit: Cool Roofs + Trees':{'ndvi':0.06,'ndbi':-0.12,'ndwi':0.01,'desc':'Combines reflective roofs and pavements with street trees for dense commercial zones.'},
    'Pocket Park / Wetland Buffer':{'ndvi':0.18,'ndbi':-0.14,'ndwi':0.08,'desc':'Converts degraded or open lots into green space and moisture-retaining buffers.'},
}

st.set_page_config(page_title='Kigali Heat Atlas',page_icon='🌿',layout='wide')
st.markdown("""<style>
.block-container{max-width:1320px;padding:2.7rem 3.5vw 3rem}
h1,h2,h3{letter-spacing:-.035em!important} h1{font-size:2.24rem!important}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:#eaf1ee}
[data-testid="stSidebar"] .block-container{padding-top:2.5rem}
[data-testid="stVerticalBlockBorderWrapper"]{background:white;border-radius:18px!important}
[data-testid="stMetricValue"]{letter-spacing:-.04em;font-weight:650}
[data-testid="stMetricLabel"] p{color:#405c68}
.eyebrow{font-size:.73rem;font-weight:750;color:#097269;letter-spacing:.14em;text-transform:uppercase}
.hero{background:linear-gradient(115deg,#102f44 5%,#124752 92%);padding:24px 27px;border-radius:18px;
color:#fff;display:flex;justify-content:space-between;flex-wrap:wrap;gap:18px;align-items:center}
.hero .place{color:#c5e7e1;font-weight:550;font-size:.93rem}
.hero .temp{font-size:clamp(2.6rem,4.1vw,4.3rem);font-weight:700;letter-spacing:-.045em;line-height:1.22}
.hero .unit{font-size:.55em;font-weight:450;letter-spacing:0}
.hero .pill{color:#142f3b;padding:4px 11px;border-radius:18px;font-size:.8rem;display:inline-block;font-weight:700}
.hero .second{font-size:2rem;font-weight:650;letter-spacing:-.03em}
.hero .sub{font-size:.87rem;color:#d2ece8}
.hero .group{min-width:150px}
.note{padding:13px 17px;border-left:3px solid #d49430;background:#fbf2dd;color:#674515;font-size:.90rem;line-height:1.55;border-radius:3px 9px 9px 3px}
.strip{padding:12px 16px;border-left:3px solid #097269;background:#ebf6f4;color:#103835;font-size:.90rem;line-height:1.5;border-radius:3px 9px 9px 3px;margin:12px 0 4px}
[data-baseweb="tab"]{padding:0 6px 9px;font-weight:600}
@media(max-width:700px){.block-container{padding:3rem 1rem 2rem}.hero{padding:20px}.hero .group{min-width:100px}.hero .second{font-size:1.55rem}}
</style>""",unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def data(digest):
    return store.observations()

@st.cache_resource(show_spinner=False)
def boot(database_path):
    return store.initialize()

d=data(boot(str(store.db_path())))
info=summary()
mid,hot=info['thresholds']
h=info['holdout']
cool_baseline=float(d['LST'].quantile(0.10))
if 'owner' not in st.session_state:
    st.session_state.owner=secrets.token_hex(24)
owner=st.session_state.owner

def download(frame,label,name):
    st.download_button(label,frame.to_csv(index=False).encode('utf-8'),name,'text/csv')

def chart(f):
    st.plotly_chart(f,use_container_width=True,theme=None,config={'displaylogo':False,'scrollZoom':False,
       'modeBarButtonsToRemove':['select2d','lasso2d','autoScale2d']})

def intro(s):
    st.markdown(f'<div class="eyebrow">{s}</div>',unsafe_allow_html=True)

def note(s):
    st.markdown(f'<div class="note">{s}</div>',unsafe_allow_html=True)

with st.sidebar:
    intro('Kigali  /  Rwanda')
    st.header('Heat Atlas')
    page=st.radio('Workspace',['Forecast','Prediction','Heat map','Model results','Saved scenarios'],label_visibility='collapsed')
    st.divider()
    if page in ['Prediction','Heat map']:
        year=st.selectbox('Observation year',sorted(d.Year.unique(),reverse=True))
        annual=d[d.Year==year]
    if page=='Prediction':
        mode=st.radio('Site selection',['Sample site','Kigali landmark','Coordinates'])
        if mode=='Sample site':
            district=st.selectbox('District',DISTRICTS)
            area=annual[annual.District==district].sort_values('LST',ascending=False)
            choice=st.selectbox('Starting point',['Typical surface','Hot surface','Cool surface','Choose a sample'])
            if choice=='Choose a sample':
                idx=st.selectbox('Sample ID',area.index.tolist(),format_func=lambda i:f'#{i+1}  ·  {d.at[i,"LST"]:.1f} °C')
            else:
                q={'Typical surface':.5,'Hot surface':.95,'Cool surface':.1}[choice]
                idx=(area.LST-area.LST.quantile(q)).abs().idxmin()
            base=d.loc[idx].to_dict()
            st.caption(f'Sample #{idx+1}  ·  {base["Latitude"]:.5f}, {base["Longitude"]:.5f}')
            site_id=str(idx)
        elif mode=='Kigali landmark':
            place=st.selectbox('Choose a Kigali location',list(KIGALI_LANDMARKS.keys()))
            lat,lon=KIGALI_LANDMARKS[place]
            base,km=nearest(annual,lat,lon)
            base.update(Latitude=lat,Longitude=lon)
            st.caption(f'{place} · inputs from nearest {year} sample ({km:.2f} km away).')
            site_id=f'{year}_{place}'
        else:
            lat=st.number_input('Latitude',value=-1.94410,step=.001,format='%.5f')
            lon=st.number_input('Longitude',value=30.06190,step=.001,format='%.5f')
            base,km=nearest(annual,lat,lon)
            base.update(Latitude=lat,Longitude=lon)
            st.caption(f'Starting inputs come from the nearest {year} sample, {km:.2f} km away. Edit them to match your site.')
            site_id=f'{year}_{lat}_{lon}'
        row={k:base[k] for k in RAW}
        edit=st.checkbox('Edit site inputs',value=mode=='Coordinates',key='edit'+mode)
        if edit:
            for k,label,lo,hi,step in [('NDVI','NDVI · vegetation',-1.,1.,.01),('NDBI','NDBI · built-up',-1.,1.,.01),
                       ('NDWI','NDWI · water index',-1.,1.,.01),('Elevation','Elevation (m)',0.,5000.,1.),('Slope','Slope (°)',0.,90.,.1)]:
                row[k]=st.number_input(label,lo,hi,float(base[k]),step=step,format='%.4f' if k in INDICES else '%.1f',key=site_id+k)
    if page!='Forecast':
        st.caption('Dry-season samples  ·  2016–2026')
    st.caption('Land surface temperature in °C. Air temperature and personal heat risk are outside the model’s scope.')

if page=='Forecast':
    from kigali_heat.outlook import show
    show(chart,download,intro,note)
elif page=='Prediction':
    try:
        result=predict(row)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    district=result['district']
    intro(f'{district} district  /  {year}')
    st.title('Surface temperature')
    pkg_name=st.session_state.get('pkg','Custom vegetation slider')
    pkg=COOLING_PACKAGES[pkg_name]
    if pkg is None:
        amount=st.session_state.get('green',.10)
        changed,res=greener(row,amount,d)
    else:
        amount=pkg['ndvi']
        changed=dict(row)
        changed['NDVI']=float(min(0.85,max(-0.5,row['NDVI']+pkg['ndvi'])))
        changed['NDBI']=float(min(0.85,max(-0.85,row['NDBI']+pkg['ndbi'])))
        changed['NDWI']=float(min(0.85,max(-0.85,row['NDWI']+pkg['ndwi'])))
        res=predict(changed)
    t=result['predicted_LST']
    alt=res['predicted_LST']
    delta=alt-t
    uhi_anomaly=t-cool_baseline
    ndvi_gain=max(0.0,changed['NDVI']-row['NDVI'])
    canopy_pct=min(100.0,round(ndvi_gain*135.0,1))
    trees_per_ha=int(round(ndvi_gain*350))
    clr={'High':'#ffb29b','Elevated':'#ffdb8c','Lower':'#9ce0c9'}[result['band']]
    st.markdown(f"""<div class="hero">
      <div class="group"><div class="place">Predicted surface</div><div class="temp">{t:.1f}<span class="unit"> °C</span></div>
      <span class="pill" style="background:{clr}">{result['band']} band</span></div>
      <div class="group"><div class="place">UHI heat anomaly</div><div class="second">{uhi_anomaly:+.1f} °C</div>
      <div class="sub">vs. Kigali green baseline ({cool_baseline:.1f} °C)</div></div>
      <div class="group"><div class="place">Intervention scenario</div><div class="second">{alt:.1f} °C</div>
      <div class="sub">{delta:+.2f} °C change</div></div>
      <div class="group"><div class="place">2026 test error</div><div class="second">{h['MAE']:.2f} °C</div>
      <div class="sub">Mean absolute error</div></div></div>""",unsafe_allow_html=True)

    c1,c2=st.columns([1.3,1],gap='medium')
    with c1:
        if alt>=hot:
            status=f"Remains above Kigali's {hot:.1f} °C hotspot cutoff ({delta:+.2f} °C)."
        elif t>=hot and alt<hot:
            status=f"Drops below Kigali's {hot:.1f} °C hotspot cutoff ({delta:+.2f} °C)."
        else:
            status=f"Stays below Kigali's {hot:.1f} °C hotspot cutoff ({delta:+.2f} °C)."
        st.markdown(
            f'<div class="strip"><b>Site assessment</b> · {uhi_anomaly:+.1f} °C above Kigali\'s green baseline. {status}</div>',
            unsafe_allow_html=True
        )
    with c2:
        st.markdown(
            f'<div class="strip"><b>Greening equivalent</b> · ~+{canopy_pct:.0f}% canopy cover (~{trees_per_ha} shade trees/ha).</div>',
            unsafe_allow_html=True
        )

    if result['outside_sample_range']:
        st.warning('Outside the observed range for '+', '.join(result['outside_sample_range'])+'. Treat this estimate as extrapolation.')
    if mode=='Sample site' and not edit:
        st.caption(f'Observed at this sample: {base["LST"]:.2f} °C. The final model was refitted on all samples, including this one.')
    elif mode=='Kigali landmark' and not edit:
        st.caption(f'Landmark preset ({place}). Starting inputs reflect the nearest {year} satellite observation.')
    else:
        st.caption('Custom input scenario. Check that the land-cover indices are plausible together.')
    left,right=st.columns([1,1.03],gap='medium')
    with left:
        with st.container(border=True):
            st.subheader('Test a cooling intervention')
            st.selectbox('Cooling strategy',list(COOLING_PACKAGES.keys()),key='pkg')
            if COOLING_PACKAGES[pkg_name] is None:
                st.slider('Increase in vegetation index (NDVI · trees or green buffer)',0.,.30,.10,.01,key='green',format='%.2f')
            else:
                st.caption(COOLING_PACKAGES[pkg_name]['desc'])
            frame=pd.DataFrame({'Index':['NDVI · vegetation','NDBI · built-up','NDWI · water'],
                              'Current':[row[k] for k in INDICES],'Scenario':[changed[k] for k in INDICES]})
            st.dataframe(frame.style.format({'Current':'{:.3f}','Scenario':'{:.3f}'}),hide_index=True,use_container_width=True)
            st.caption('Indicative planning simulation based on Kigali dry-season relationships. Verify site conditions before budgeting.')
            if pkg is None and changed['NDVI']-row['NDVI']<amount-1e-6:
                st.info('The NDVI increase is limited by the observed range.')
            if st.button('Save comparison',type='primary',use_container_width=True):
                store.save(owner,row,changed)
                st.toast('Comparison saved for this session.')
    with right:
        with st.container(border=True):
            st.subheader(f'Observed heat · {year}')
            chart(point_map(annual,row,310))
            st.caption('The diamond marks your site. Hover over a sample to see its observed temperature.')
    note(f'Check the observed map before ruling out a hotspot. The validation model flagged {info["hot"]["true_positive"]} of {info["hot"]["actual"]} hot samples in 2026.')
    with st.expander('Show more · inputs, thresholds and assumptions'):
        st.dataframe(pd.DataFrame([row,changed],index=['Starting site','Scenario'])[RAW].round(5),use_container_width=True)
        st.write(f'Below {mid:.2f} °C is lower, up to but excluding {hot:.2f} °C is elevated, and higher values fall in the high band. The cutoffs use the 2016–2025 median and 90th percentile. Kigali green baseline ({cool_baseline:.1f} °C) uses the 10th percentile.')
        st.write('Tree-per-hectare figures are indicative planning equivalents (~350 mature shade trees/ha at full canopy closure).')
elif page=='Heat map':
    intro(f'Kigali  /  {year}')
    st.title('Observed surface heat')
    one,two=st.columns([1.2,1])
    region=one.selectbox('Map area',['All districts']+DISTRICTS)
    hotonly=two.checkbox(f'Only show high sites (≥ {hot:.2f} °C)')
    area=annual if region=='All districts' else annual[annual.District==region]
    subset=area[area.LST>=hot] if hotonly else area
    cols=st.columns(3)
    cols[0].metric('Displayed samples',f'{len(subset):,}')
    cols[1].metric('Mean of displayed sites',f'{subset.LST.mean():.2f} °C' if len(subset) else '—')
    cols[2].metric('High share in area',f'{(area.LST>=hot).mean():.1%}')
    l,r=st.columns(2)
    with l:
        st.subheader('Sample locations')
        chart(point_map(subset,height=355))
    with r:
        st.subheader('All district means by year')
        chart(trend(d))
    st.caption('Each point is an observation. Years sample different sites. District outlines from Open Data Rwanda via geoBoundaries, 2012, CC BY 4.0.')
    st.subheader('Priority hotspot ranking')
    top_sites=subset.sort_values('LST',ascending=False).head(12).copy()
    if len(top_sites):
        roi_vals=[]
        for _,srow in top_sites.iterrows():
            sdict={k:float(srow[k]) for k in RAW}
            _,sres=greener(sdict,0.12,d)
            roi_vals.append(round(sres['predicted_LST']-predict(sdict)['predicted_LST'],2))
        top_sites['UHI Anomaly (°C)']=(top_sites['LST']-cool_baseline).round(2)
        top_sites['Est. Cooling (+0.12 NDVI)']=[f'{v:+.2f} °C' for v in roi_vals]
        shown=top_sites[['District','LST','UHI Anomaly (°C)','Est. Cooling (+0.12 NDVI)','Latitude','Longitude','NDVI','NDBI','Elevation']]
        st.dataframe(shown.round(4),hide_index=True,use_container_width=True)
        download(shown,'Download priority ranking','kigali_priority_hotspots.csv')
elif page=='Model results':
    intro('Independent test  /  2026')
    st.title('How accurate are the site estimates?')
    cols=st.columns(3)
    for col,k,label in zip(cols,['MAE','RMSE','R2'],['Mean absolute error','Root mean squared error','R²']):
        col.metric(label,f"{h[k]:.3f}" if k=='R2' else f"{h[k]:.2f} °C")
    st.write(f'{info["model"]} regression led the 15-model comparison. Removing year lowered validation RMSE to {info["cv_rmse"]:.2f} °C. The test used {h["n"]} observations withheld from selection and training. The final app uses all {len(d):,} samples.')
    note(f'The hottest sites are often underestimated. Of {info["hot"]["actual"]} observed high sites, {info["hot"]["true_positive"]} were flagged correctly. Use the observed map and field checks alongside every estimate.')
    tab1,tab2,tab3=st.tabs(['Test errors','Heat drivers','15 models'])
    with tab1:
        st.image(str(RESULTS/'errors.png'),use_container_width=True)
        st.dataframe(pd.read_csv(RESULTS/'diagnostics.csv').round(3),hide_index=True,use_container_width=True)
        st.caption('Negative bias means underprediction. R² within a narrow temperature band is sensitive to the small variance in that band.')
    with tab2:
        st.image(str(RESULTS/'associations.png'),use_container_width=True)
        st.write('Dark lines join the mean temperature in each equal-count group. Shuffling one input at a time measures how much the fitted model relies on it. The increase is in RMSE (°C) over 12 shuffles. The correlated indices cannot be interpreted as independent causes.')
        st.dataframe(pd.read_csv(RESULTS/'importance.csv').round(3),hide_index=True,use_container_width=True)
    with tab3:
        st.write('Mean results across validation years 2022–2025. Each fold trained on earlier years. SD is the standard deviation of yearly RMSE.')
        board=pd.read_csv(RESULTS/'leaderboard.csv').drop(columns='ID')
        st.dataframe(board.round(4),hide_index=True,use_container_width=True,height=565)
        download(board,'Download comparison','models.csv')
else:
    intro('Session history')
    st.title('Saved scenarios')
    st.caption('Only this browser session can retrieve these comparisons in the app. Export before refreshing. SQLite storage is temporary by default.')
    saved=store.history(owner)
    if saved.empty:
        st.info('Use Save comparison on the Prediction page to keep a scenario here.')
    else:
        st.dataframe(saved.iloc[:,:5].round(2),hide_index=True,use_container_width=True)
        download(saved,'Export scenarios with inputs','scenarios.csv')
        if st.button('Clear my saved scenarios'):
            store.clear(owner)
            st.rerun()
