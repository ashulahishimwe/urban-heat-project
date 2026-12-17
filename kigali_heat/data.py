"""Shared input contract, spatial lookup and deterministic features."""
import json
from pathlib import Path
from functools import lru_cache
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
if (Path(__file__).resolve().parent / "assets").is_dir():
    ROOT = Path(__file__).resolve().parent / "assets"
SOURCE = ROOT / 'data/Kigali_UHI_ML_2016_2026.csv'
RESULTS = ROOT / 'results'
MODELS = ROOT / 'models'
RAW = ['Year','Latitude','Longitude','NDVI','NDBI','NDWI','Elevation','Slope']
INDICES = ['NDVI','NDBI','NDWI']
DISTRICTS = ['Gasabo','Kicukiro','Nyarugenge']

@lru_cache(maxsize=1)
def polygons():
    fc = json.loads((ROOT/'data/kigali.geojson').read_text(encoding='utf-8'))
    return {f['properties']['shapeName']:shape(f['geometry']) for f in fc['features']}

def locate(d):
    out = np.full(len(d), 'Unassigned', dtype=object)
    for name, poly in polygons().items():
        out[shapely.intersects_xy(poly, d.Longitude.to_numpy(), d.Latitude.to_numpy())] = name
    return out

def valid(d):
    mask = (np.isfinite(d[RAW]).all(axis=1) & d.Year.between(2016,2026)
            & (d.Year % 1 == 0) & d.Latitude.between(-2.2,-1.65)
            & d.Longitude.between(29.85,30.4) & d.Elevation.between(0,5000)
            & d.Slope.between(0,90) & d[INDICES].abs().le(1).all(axis=1))
    return mask

def clean(source=SOURCE):
    raw = pd.read_csv(source)
    raw.columns = raw.columns.str.strip()
    d = raw[RAW+['LST']].apply(pd.to_numeric, errors='coerce')
    good = valid(d) & np.isfinite(d.LST) & d.LST.between(-50,90)
    kept = d.loc[good].drop_duplicates().copy().reset_index(drop=True)
    kept.Year = kept.Year.astype(int)
    kept['District'] = locate(kept)
    audit = dict(input_rows=len(raw), invalid=int((~good).sum()),
                 missing_cells=int(d.isna().sum().sum()), duplicates=int(good.sum()-len(kept)),
                 retained=len(kept), unassigned=int((kept.District=='Unassigned').sum()),
                 previously_excluded=int((~((kept.LST>20)&(kept.LST<39))).sum()))
    return kept, audit

def features(frame, mode='full'):
    x = frame.loc[:,RAW].astype(float).copy()
    if mode != 'raw':
        x['Built_minus_green'] = x.NDBI - x.NDVI
        x['Built_x_green'] = x.NDBI * x.NDVI
        x['Green_squared'] = x.NDVI ** 2
        x['East_x_north'] = (x.Longitude - 30.12) * (x.Latitude + 1.94)
        x['Relief_x_slope'] = (x.Elevation - 1500) * np.sin(np.deg2rad(x.Slope))
    if mode in ('extended','terrain'):
        x['Built_squared'] = x.NDBI ** 2
        x['Water_squared'] = x.NDWI ** 2
        x['Built_x_water'] = x.NDBI * x.NDWI
        x['Green_x_water'] = x.NDVI * x.NDWI
        x['East_squared'] = (x.Longitude-30.12)**2
        x['North_squared'] = (x.Latitude+1.94)**2
        x['Elevation_squared'] = ((x.Elevation-1500)/100)**2
        x['Log_slope'] = np.log1p(x.Slope)
    if mode == 'terrain':
        for c in INDICES:
            x[c+'_x_elevation'] = x[c]*(x.Elevation-1500)/100
            x[c+'_x_slope'] = x[c]*x.Slope
            x[c+'_x_east'] = x[c]*(x.Longitude-30.12)
            x[c+'_x_north'] = x[c]*(x.Latitude+1.94)
    if mode == 'no_year':
        x = x.drop(columns='Year')
    return x
