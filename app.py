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
.takeaway{padding:13px 17px;border-left:3px solid #097269;background:#ebf6f4;color:#103835;font-size:.92rem;line-height:1.55;border-radius:3px 9px 9px 3px;margin:12px 0 4px}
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
    amount=st.session_state.get('green',.1)
    changed,res=greener(row,amount,d)
    t=result['predicted_LST']
    alt=res['predicted_LST']
    delta=alt-t
    clr={'High':'#ffb29b','Elevated':'#ffdb8c','Lower':'#9ce0c9'}[result['band']]
    st.markdown(f"""<div class="hero">
      <div class="group"><div class="place">Predicted surface</div><div class="temp">{t:.1f}<span class="unit"> °C</span></div>
      <span class="pill" style="background:{clr}">{result['band']} band</span></div>
      <div class="group"><div class="place">Greener scenario</div><div class="second">{alt:.1f} °C</div>
      <div class="sub">{delta:+.2f} °C change</div></div>
      <div class="group"><div class="place">2026 test error</div><div class="second">{h['MAE']:.2f} °C</div>
      <div class="sub">Mean absolute error</div></div></div>""",unsafe_allow_html=True)

    if alt>=hot:
        shift_msg=f"remains above Kigali's hotspot threshold ({hot:.2f} °C)—priority field inspection and cooling measures recommended."
    elif t>=hot and alt<hot:
        shift_msg=f"brings this site <b>below</b> Kigali's hotspot threshold ({hot:.2f} °C), moving it out of the high-risk heat zone."
    else:
        shift_msg=f"keeps this site below Kigali's hotspot threshold ({hot:.2f} °C)."

    action_tip={
        'High':'<b>Recommended planning action:</b> Prioritize shade-tree corridors, vegetated buffers, and high-albedo (cool) roofing materials after on-site verification.',
        'Elevated':'<b>Recommended planning action:</b> Protect existing street trees, add green setbacks, and favor permeable paving in new developments.',
        'Lower':'<b>Recommended planning action:</b> Preserve existing tree canopy and wetland buffers to prevent future urban heat buildup.',
    }[result['band']]

    st.markdown(
        f'<div class="takeaway"><b>Plain-language takeaway:</b> Increasing vegetation here shifts surface temperature by '
        f'<b>{delta:+.2f} °C</b> (from <b>{t:.1f} °C</b> to <b>{alt:.1f} °C</b>), which {shift_msg}<br>{action_tip}</div>',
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
            st.subheader('Test a greener site')
            st.slider('Increase in vegetation index (NDVI · e.g., street trees or green buffer)',0.,.30,.10,.01,key='green',format='%.2f')
            frame=pd.DataFrame({'Index':['NDVI · vegetation','NDBI · built-up','NDWI · water'],


     
      
