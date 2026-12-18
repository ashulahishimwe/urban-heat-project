"""Streamlit view for the independently fitted time-series model."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from .data import RESULTS, polygons
from .views import style, NAVY, SALMON
from .forecast import AREAS, load, table

BLUE = '#186b8b'


def time_chart(hist, series, selected, limit):
    f = go.Figure()
    def line(x,y,name,color,dash='solid'):
        f.add_trace(go.Scatter(x=list(x),y=list(y),name=name,mode='lines+markers',
                              line=dict(color=color,width=2.8,dash=dash),
                              marker=dict(size=6),hovertemplate='%{x} · %{y:.2f} °C<extra>'+name+'</extra>'))
    f.add_trace(go.Scatter(x=series.Year.tolist()+series.Year.tolist()[::-1],
                           y=series.Upper_C.tolist()+series.Lower_C.tolist()[::-1],
                           fill='toself',line=dict(width=0),fillcolor='rgba(228,143,53,.17)',
                           name='Model range',hoverinfo='skip',legendrank=4))
    line(hist.Year,hist.Observed_C,'Observed',BLUE)
    short = series[series.Year<=limit]
    line([hist.Year.iat[-1],*short.Year],[hist.Observed_C.iat[-1],*short.Forecast_C],
         'Forecast',SALMON,'dash')
    more = series[series.Year>=limit]
    if len(more)>1:
        line(more.Year,more.Forecast_C,'Extended','#886220','dot')
    f.add_trace(go.Scatter(x=[selected.Year],y=[selected.Forecast_C],mode='markers',
        marker=dict(size=13,color=SALMON,line=dict(color='white',width=2)),showlegend=False,
        hovertemplate='%{x} · %{y:.2f} °C<extra></extra>'))
    f.add_annotation(x=selected.Year,y=selected.Forecast_C,showarrow=False,
          text=f'<b>{selected.Year} · {selected.Forecast_C:.1f}°</b>',yshift=40,
          xanchor='right' if selected.Year>series.Year.max()-2 else 'left' if selected.Year<=hist.Year.max()+2 else 'center',
          bgcolor='rgba(255,255,255,.93)',font=dict(color=NAVY,size=13),borderpad=3)
    f.update_yaxes(gridcolor='#e0e8e6',ticksuffix='°',nticks=6)
    f.update_xaxes(tickmode='auto',nticks=7,tickformat='d',showgrid=False,
                   range=[hist.Year.min()-.5,series.Year.max()+.6])
    return style(f,337).update_layout(margin=dict(t=65,l=42,r=10,b=36),
        legend=dict(orientation='h',y=1.06,x=0,font=dict(size=11),traceorder='normal'))


def district_chart(data, selected):
    """A single value per district. Fixed legend scale across forecast years."""
    f=go.Figure()
    colors=['#73b9d4','#c2e3e0','#f6dc8d','#ef935f','#c84f37']
    centers={'Gasabo':(30.133,-1.867),'Kicukiro':(30.151,-2.014),'Nyarugenge':(30.031,-1.977)}
    for name,poly in polygons().items():
        t=data.loc[data.Area==name,'Forecast_C'].iat[0]
        x,y=poly.simplify(.00042).exterior.xy
        color=colors[min(4,max(0,int(t-31)))]
        f.add_trace(go.Scatter(x=list(x),y=list(y),mode='lines',fill='toself',
                    fillcolor=color,line=dict(width=2.7,color='white'),showlegend=False,
                    hoveron='fills',hovertemplate=f'{name} · {t:.2f} °C<extra></extra>'))
    for name,(x,y) in centers.items():
        val=data.loc[data.Area==name,'Forecast_C'].iat[0]
        hi=selected==name
        f.add_annotation(x=x,y=y,text=f'{name}<br><b>{val:.1f} °C</b>',showarrow=False,
                font=dict(color='white' if hi else NAVY,size=12),borderpad=4,
                bgcolor=NAVY if hi else 'rgba(255,255,255,.9)')
    f.update_xaxes(visible=False,range=[29.962,30.292],constrain='domain')
    f.update_yaxes(visible=False,range=[-2.087,-1.776],scaleanchor='x',scaleratio=1)
    return style(f,337).update_layout(margin=dict(l=1,r=1,t=4,b=1))


def show(chart, download, intro, note):
    obj=load()
    origin=obj['origin']
    limit=origin+obj['checked_leads']
    with st.sidebar:
        area=st.selectbox('Forecast area',AREAS)
        year=st.selectbox('Forecast year',list(range(origin+1,obj['end']+1)))
        st.caption(f"Observations through {origin}. Horizons beyond {limit} are exploratory.")
    history=pd.read_csv(RESULTS/'forecast_history.csv')
    hist=history[history.Area==area]
    all_rows=table(obj)
    path=all_rows[all_rows.Area==area]
    current=all_rows[all_rows.Year==year]
    point=path.loc[path.Year==year].iloc[0]
    long=year>limit
    intro(f'{area}  /  Dry season  /  {year}')
    st.title('Surface heat forecast' if not long else 'Extended surface heat outlook')
    st.markdown(f"""<div class="hero">
    <div class="group"><div class="place">{year} mean surface temperature</div>
    <div class="temp">{point.Forecast_C:.1f}<span class="unit"> °C</span></div>
    <div class="sub">{area} · {int(point.Lead)} year{'s' if point.Lead>1 else ''} ahead</div></div>
    <div class="group"><div class="place">Approximate 80% model range</div>
    <div class="second">{point.Lower_C:.1f}–{point.Upper_C:.1f} °C</div>
    <div class="sub">For the seasonal mean</div></div>
    <div class="group"><div class="place">Change from {origin}</div>
    <div class="second">{point.Change_C:+.1f} °C</div>
    <div class="sub">{origin} observed mean · {point.Last_observed_C:.1f} °C</div></div></div>""",
                unsafe_allow_html=True)
    if long:
        note(f'Exploratory only. We tested forecasts up to five years ahead. No error estimate is available for {year}. The range excludes future changes in climate and land use.')
    else:
        st.caption(f'In {int(point.Trials)} historical checks at this horizon, the average absolute error for {area} was {point.MAE_C:.2f} °C. The shaded range is approximate. Small changes can fall within normal year-to-year variation.')
    l,r=st.columns([1.55,1])
    with l:
        with st.container(border=True):
            st.subheader(f'{area} over time')
            chart(time_chart(hist,path,point,limit))
            st.caption(f'Blue shows observed means. Dashes show forecasts through {min(limit,obj["end"])}.'+
                       (' Dots mark longer extrapolations.' if obj['end']>limit else ''))
    with r:
        with st.container(border=True):
            st.subheader(f'District averages · {year}')
            chart(district_chart(current,area))
            st.caption('Warmer colours indicate hotter district averages. The map cannot identify individual hotspots.')
    st.subheader('Compare future years')
    out=all_rows.pivot(index='Year',columns='Area',values='Forecast_C')[AREAS].reset_index()
    out['Evidence']=['Historical checks' if y<=limit else 'Exploratory only' for y in out.Year]
    st.dataframe(out.style.format({area:'{:.2f} °C' for area in AREAS}),hide_index=True,
                 use_container_width=True,height=min(394,39+len(out)*35))
    download(all_rows,'Download forecasts and ranges','kigali_forecasts.csv')
    st.caption(f'The model uses {origin-obj["first"]+1} annual averages from changing sample locations. It estimates the mean of comparable surface readings. Air temperature, individual buildings and daily weather require other data.')
    with st.expander('How the forecast works and how we tested it'):
        st.write(f"Selected method · **{obj['method']}**. The comparison used only observations available at each forecast date. The tests also informed model choice, so they are not an independent performance guarantee.")
        if obj['method']=='Recent + damped':
            st.write('The forecast gives equal weight to the last three years and a fitted trend. Each next step carries 75% of the preceding slope, so the trend gradually levels off.')
        st.write('We give each horizon equal weight. Half the score comes from Kigali and half from the three districts together. Smaller errors are better.')
        board=pd.read_csv(RESULTS/'forecast_comparison.csv')
        st.dataframe(board[['Method','Balanced_MAE_C']].rename(columns={'Balanced_MAE_C':'Average error (°C)'}).round(3),hide_index=True,use_container_width=True)
        st.write(f'**{area} by forecast horizon**')
        perf=pd.DataFrame(obj['skill'])
        st.dataframe(perf[perf.Area==area][['Lead','Trials','MAE_C','Bias_C']].rename(
            columns={'Lead':'Years ahead','Trials':'Checks','MAE_C':'Mean absolute error (°C)','Bias_C':'Mean signed error (°C)'}).round(2),
            hide_index=True,use_container_width=True)
        st.caption('The interval uses historical variation around a trend. Its 80% level assumes stable sampling and independent, similar annual deviations. These assumptions are unverified. Larger shifts in climate or land use can put future outcomes outside it.')
        download(pd.read_csv(RESULTS/'forecast_trials.csv'),'Download all historical checks','forecast_trials.csv')
        st.caption('District outlines from Open Data Rwanda via geoBoundaries, 2012, CC BY 4.0.')
