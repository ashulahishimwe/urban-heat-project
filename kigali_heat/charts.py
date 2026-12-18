"""Offline static graphics for analysis and the notebook."""
import json
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd
from .data import RESULTS,RAW,polygons

teal, dark, red, gold = '#087D76','#17344A','#BD462D','#E29B30'
def axes(rows=1,cols=2,h=3.7):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                        'axes.edgecolor':'#C1CFD1','axes.labelcolor':dark,'text.color':dark,
                        'xtick.color':dark,'ytick.color':dark,'axes.titleweight':'bold',
                        'axes.titlelocation':'left','axes.titlepad':12})
    f,a=plt.subplots(rows,cols,figsize=(10.8,h),layout='constrained')
    for ax in np.ravel(a):
        ax.grid(axis='y',alpha=.14)
        ax.set_axisbelow(True)
    return f,a

def save(f,name):
    f.savefig(RESULTS/(name+'.png'),dpi=175,facecolor='white')
    plt.close(f)

def describe(d):
    f,(a,b)=axes()
    s=d.groupby('Year').LST.mean()
    a.plot(s.index,s,'o-',color=teal,lw=2.5,ms=5)
    a.set(title='Annual sample means',ylabel='Surface temperature (°C)',ylim=(29,36),xticks=range(2016,2027,2))
    for y in [2017,2023,2026]:
        a.annotate(f'{s[y]:.1f}°',(y,s[y]),xytext=(0,10),textcoords='offset points',ha='center')
    b.hist(d.LST,bins=np.arange(19,46),color=teal,edgecolor='white')
    b.set(title=f'All {len(d):,} observations',xlabel='Surface temperature (°C)',ylabel='Samples')
    b.axvline(39,color=red,ls='--')
    b.text(39.4,b.get_ylim()[1]*.8,'39°C',color=red)
    save(f,'overview')
    f,(a,b)=axes(h=4.6)
    colors=LinearSegmentedColormap.from_list('heat',['#235586','#32A59B','#F3D57E','#DB712E','#9F2831'])
    z=d[d.Year==2026].sort_values('LST')
    for name,p in polygons().items():
        a.plot(*p.exterior.xy,c=dark,lw=.7)
    sc=a.scatter(z.Longitude,z.Latitude,c=z.LST,s=10,cmap=colors,vmin=27,vmax=41)
    a.set_aspect('equal')
    a.set(title='Sampled locations in 2026',xlabel='Longitude',ylabel='Latitude')
    f.colorbar(sc,ax=a,shrink=.72,label='LST (°C)')
    for (name,g),c in zip(d.groupby('District'),[teal,red,dark]):
        v=g.groupby('Year').LST.mean()
        b.plot(v.index,v,'o-',label=name,c=c,lw=2,ms=4)
    b.set(title='District sample means',ylabel='LST (°C)',xticks=range(2016,2027,2),ylim=(28,37.6))
    b.legend(frameon=False,loc='upper center',ncol=3,fontsize=9)
    save(f,'district_map')
    f,(a,b)=axes()
    for ax,x,lab,c in [(a,'NDVI','Vegetation index',teal),(b,'NDBI','Built-up index',red)]:
        ax.scatter(d[x],d.LST,s=5,c=c,alpha=.09,edgecolors='none')
        q=d.groupby(pd.qcut(d[x],20,duplicates='drop'),observed=True)[[x,'LST']].mean()
        ax.plot(q[x],q.LST,'o-',c=dark,ms=4)
        ax.set(title=f'{lab}  ·  r = {d[x].corr(d.LST):.2f}',xlabel=x,ylabel='LST (°C)')
    save(f,'associations')

def diagnose():
    d=pd.read_csv(RESULTS/'holdout.csv')
    f,(a,b)=axes(h=3.8)
    a.scatter(d.LST,d.Prediction,c=teal,s=10,alpha=.32,edgecolors='none')
    a.plot([25,43],[25,43],'--',c=dark,lw=1.3)
    a.set(title='Observed and predicted temperatures',xlabel='Observed (°C)',ylabel='Predicted (°C)',xlim=(25,43),ylim=(25,43))
    b.scatter(d.LST,d.Error,s=10,c=np.where(d.LST>=json.loads((RESULTS/'metrics.json').read_text())['thresholds'][1],red,teal),alpha=.36,edgecolors='none')
    b.axhline(0,c=dark,ls='--',lw=1.2)
    b.set(title='Underestimation at the hot end',xlabel='Observed (°C)',ylabel='Prediction minus observation (°C)')
    save(f,'errors')


def forecast_chart():
    """Render the time series used by the report and workflow notebook."""
    hist = pd.read_csv(RESULTS/'forecast_history.csv').query("Area == 'Kigali'")
    path = pd.read_csv(RESULTS/'forecasts.csv').query("Area == 'Kigali'")
    stop = hist.Year.max()
    f, ax = axes(1,1,3.95)
    ax.plot(hist.Year,hist.Observed_C,'o-',color='#17638D',lw=2.2,ms=5,label='Observed mean')
    ax.fill_between(path.Year.to_numpy(),path.Lower_C.to_numpy(),path.Upper_C.to_numpy(),
                    color='#fbe9cf',alpha=.85,label='Approximate 80% model range')
    short=path[path.Trials>0]
    ax.plot([stop,*short.Year],[hist.Observed_C.iat[-1],*short.Forecast_C],
            'o--',color=red,lw=2,ms=4,label='Forecast')
    far=path[path.Year>=short.Year.max()]
    if len(far)>1:
        ax.plot(far.Year,far.Forecast_C,':',color='#89560e',lw=2.6,label='Exploratory')
    ax.set_title('Kigali   /   Dry-season mean surface temperature (°C)')
    ax.set_xticks(range(int(hist.Year.min()),int(path.Year.max())+1,max(1,int((path.Year.max()-hist.Year.min())/10))))
    ax.margins(x=.025,y=.09)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.10),ncol=4,frameon=False,fontsize=9)
    save(f,'forecast')
