"""Reproducible descriptive tables. Use observed LST only for summaries."""
import json
from .data import RESULTS, RAW

def summarize(d,audit):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS/'audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    d.to_csv(RESULTS/'clean.csv',index=False)
    d[RAW+['LST']].describe().T.to_csv(RESULTS/'statistics.csv')
    d[RAW+['LST']].corr().to_csv(RESULTS/'correlations.csv')
    for groups,name in [(['Year'],'annual'),(['District'],'districts'),(['Year','District'],'district_year')]:
        stats=d.groupby(groups).LST.agg(['count','mean','median','min','max','std'])
        stats.to_csv(RESULTS/(name+'.csv'))
    p90=float(d.loc[d.Year<2026,'LST'].quantile(.90))
    hot=d.assign(Hot=d.LST>=p90).groupby(['Year','District']).Hot.agg(['sum','mean','size'])
    hot.to_csv(RESULTS/'hotspot_counts.csv')
    d.loc[d.LST>=p90].sort_values('LST',ascending=False).to_csv(RESULTS/'hotspots.csv',index=False)
    return hot
