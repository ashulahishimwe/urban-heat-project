"""Shared inference, sample lookup and scenario calculations."""
import hashlib
import json
from functools import lru_cache
import joblib
import numpy as np
import pandas as pd
from .data import MODELS,RESULTS,RAW,INDICES,valid,locate

@lru_cache(maxsize=1)
def summary():
    return json.loads((RESULTS/'metrics.json').read_text(encoding='utf-8'))

@lru_cache(maxsize=1)
def estimator():
    path=MODELS/'final_1st_model.joblib'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=summary()['model_sha256']:
        raise ValueError('The exported model and results differ. Restore both or retrain.')
    return joblib.load(path)

def band(temp):
    mid,hot=summary()['thresholds']
    return 'High' if temp>=hot else ('Elevated' if temp>=mid else 'Lower')

def predict(row):
    x=pd.DataFrame([{k:row[k] for k in RAW}]).astype(float)
    if not valid(x).iloc[0]:
        raise ValueError('Check the year, coordinates, indices and terrain values.')
    district=locate(x)[0]
    if district=='Unassigned':
        raise ValueError('Coordinates must fall inside the three Kigali district boundaries.')
    outside=[k for k,(lo,hi) in summary()['bounds'].items() if not lo-1e-7<=x[k].iloc[0]<=hi+1e-7]
    temp=float(estimator().predict(x)[0])
    return dict(predicted_LST=temp,unit='°C',district=district,band=band(temp),
                model=summary()['model'],outside_sample_range=outside)

def greener(row,amount,observations):
    """Move NDVI up and shift the other two indices by empirical local slopes."""
    x={k:float(row[k]) for k in RAW}
    if not 0<=amount<=.30:
        raise ValueError('Use an NDVI increase between 0 and 0.30.')
    group=observations.loc[observations.District==predict(row)['district']]
    distances=((group.Latitude-x['Latitude'])/.04)**2+((group.Longitude-x['Longitude'])/.04)**2
    distances+=((group.Elevation-x['Elevation'])/120)**2+((group.NDVI-x['NDVI'])/.20)**2
    near=group.loc[distances.nsmallest(300).index]
    upper=summary()['bounds']['NDVI'][1]
    change=min(amount,max(0,upper-x['NDVI']))
    x['NDVI']+=change
    for col in ['NDBI','NDWI']:
        slope=near.NDVI.cov(near[col])/near.NDVI.var()
        if change>0:
            x[col]=float(np.clip(x[col]+change*slope,*summary()['bounds'][col]))
    return x,predict(x)

def nearest(d,lat,lon):
    km=111.195*np.sqrt((d.Latitude-lat)**2+((d.Longitude-lon)*np.cos(np.deg2rad(lat)))**2)
    return d.loc[km.idxmin()].to_dict(),float(km.min())
