"""Plotly views work without map tiles or a map service."""
import plotly.graph_objects as go
from .data import polygons
import numpy as np

TEAL='#087970'
NAVY='#153448'
SALMON='#BC4D32'
PALETTE=[TEAL,SALMON,'#6252A0']

def style(fig,height):
    fig.update_layout(height=height,margin=dict(l=5,r=10,t=15,b=10),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Arial',color=NAVY,size=13),hoverlabel=dict(bgcolor='white'),
        legend=dict(orientation='h',y=1.04,x=0),template='none')
    return fig

def point_map(samples,selected=None,height=420):
    fig=go.Figure()
    for name,p in polygons().items():
        x,y=p.simplify(.00045).exterior.xy
        fig.add_trace(go.Scatter(x=list(x),y=list(y),mode='lines',fill='toself',
            line=dict(width=1.3,color='#8EABA7'),fillcolor='#EDF3F1',
            showlegend=False,hoverinfo='skip'))
    fig.add_trace(go.Scattergl(x=samples.Longitude,y=samples.Latitude,mode='markers',
        showlegend=False,marker=dict(size=6,opacity=.89,color=samples.LST,cmin=25,cmax=41,
        colorscale=['#28558B','#1B9B97','#F0CC69','#E57935','#A32D39'],
        colorbar=dict(title='°C',thickness=10,len=.76,tickvals=[25,29,33,37,41],x=.995)),
        customdata=samples[['District','LST','NDVI','NDBI']].to_numpy(),
        hovertemplate='<b>%{customdata[0]} · %{customdata[1]:.2f} °C</b><br>%{y:.5f}, %{x:.5f}<br>NDVI %{customdata[2]:.2f} · NDBI %{customdata[3]:.2f}<extra></extra>'))
    for name,x,y in [('Gasabo',30.134,-1.872),('Kicukiro',30.148,-2.015),('Nyarugenge',30.035,-1.983)]:
        fig.add_annotation(x=x,y=y,text=name,showarrow=False,bgcolor='rgba(255,255,255,.80)',
             font=dict(size=11,color=NAVY),borderpad=2)
    if selected:
        fig.add_trace(go.Scatter(x=[selected['Longitude']],y=[selected['Latitude']],mode='markers',
             marker=dict(size=17,color=NAVY,line=dict(width=3,color='white'),symbol='diamond'),
             hovertemplate='Selected site<extra></extra>',showlegend=False))
    fig.update_xaxes(visible=False,range=[29.965,30.29],constrain='domain')
    fig.update_yaxes(visible=False,range=[-2.09,-1.77],scaleanchor='x',scaleratio=1)
    return style(fig,height)

def trend(d):
    f=go.Figure()
    for (name,g),c in zip(d.groupby('District'),PALETTE):
        y=g.groupby('Year').LST.mean()
        f.add_trace(go.Scatter(x=y.index,y=y,name=name,line=dict(width=2.5,color=c),
            mode='lines+markers',hovertemplate='%{x} · %{y:.2f} °C<extra>%{fullData.name}</extra>'))
    f.update_yaxes(gridcolor='#dae4e3',ticksuffix='°',range=[28,37])
    f.update_xaxes(dtick=2)
    return style(f,340).update_layout(margin=dict(l=45,r=19,t=48,b=42),legend=dict(orientation='h',y=1.05,x=0))
