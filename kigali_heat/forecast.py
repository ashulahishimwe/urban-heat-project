"""Forecast the mean dry-season surface temperature of a comparable annual sample.

All fits use annual time series. Individual sites are not repeated time points.
"""
from functools import lru_cache
from numbers import Integral
from pathlib import Path
import hashlib
import json
import pickle

import joblib
import numpy as np
import pandas as pd
from scipy.stats import t

from .data import MODELS, RESULTS, DISTRICTS, locate

AREAS = ['Kigali', *DISTRICTS]
METHODS = ['Last year', 'Historical mean', 'Three-year mean', 'Linear trend',
           'Damped trend', 'Recent + damped']
DAMPING = 0.75
MIN_TRAIN = 5
CHECKED = 5


def annual_samples(data):
    """One time point per year and area. The city mean weights individual samples equally."""
    d = data[['Year', 'District', 'LST']].copy()
    if (d.empty or not d.District.isin(DISTRICTS).all() or
            not np.isfinite(d[['Year', 'LST']]).all().all() or
            not (d.Year % 1 == 0).all() or not d.LST.between(-50, 90).all()):
        raise ValueError('Expected finite annual observations in the three Kigali districts.')
    d.Year = d.Year.astype(int)
    city = d.groupby('Year').LST.mean()
    times = d.groupby(['Year', 'District']).LST.mean().unstack().reindex(columns=DISTRICTS)
    times.insert(0, 'Kigali', city)
    if times.isna().any().any() or not np.all(np.diff(times.index) == 1):
        raise ValueError('Every year must be consecutive and contain all three districts.')
    if len(times) < MIN_TRAIN + CHECKED + 1:
        raise ValueError('Need at least 11 complete dry seasons for this evaluation.')
    return times


def extra_years(data, path):
    """Append only new dry seasons to the forecast sample, never to the site estimator."""
    x = pd.read_csv(path)
    x.columns = x.columns.str.strip()
    cols = ['Year', 'Latitude', 'Longitude', 'LST']
    if not set(cols) <= set(x.columns):
        raise ValueError('Provide Year, Latitude, Longitude and LST in the added CSV.')
    x = x[cols].apply(pd.to_numeric, errors='raise')
    if (x.empty or not np.isfinite(x).all().all() or x.Year.min() <= data.Year.max()
            or x.duplicated(['Year','Latitude','Longitude']).any()):
        raise ValueError('Supply only new years, one reading per location per season.')
    x['District'] = locate(x)
    combined = pd.concat([data[cols+['District']], x], ignore_index=True)
    annual_samples(combined)
    return combined


def fit(y):
    """Fit an OLS trend with centred years, plus level and residual statistics."""
    y = np.asarray(y, dtype=float)
    n = len(y)
    if n < MIN_TRAIN or y.ndim != 1 or not np.isfinite(y).all():
        raise ValueError('The model needs at least five consecutive annual means.')
    x = np.arange(n) - (n-1)/2
    slope = x @ y / (x @ x)
    residual = y - y.mean() - slope*x
    return dict(n=n, mean=float(y.mean()), recent=float(y[-3:].mean()), last=float(y[-1]),
                slope=float(slope), scatter=float(np.sqrt(residual @ residual / (n-2))))


def estimate(state, lead, method):
    """Return a point forecast. Inputs only come from data at the forecast origin."""
    dx = DAMPING*(1-DAMPING**lead)/(1-DAMPING)
    last_fit = state['mean'] + state['slope']*(state['n']-1)/2
    damped = last_fit + state['slope']*dx
    return float({'Last year':state['last'], 'Historical mean':state['mean'],
                  'Three-year mean':state['recent'], 'Linear trend':last_fit+state['slope']*lead,
                  'Damped trend':damped, 'Recent + damped':(state['recent']+damped)/2}[method])


def margin(state, lead, method):
    """Illustrative 80% range. Use linear forecast weights and annual residual scatter.

    The t multiplier is a working approximation. It does not allow for changes
    to future climate, sampling, land use, trend misspecification or model choice.
    """
    n = state['n']
    x = np.arange(n)-(n-1)/2
    level = np.ones(n)/n
    recent = (np.arange(n) >= n-3)/3
    step = DAMPING*(1-DAMPING**lead)/(1-DAMPING)
    damped = level + x*(x[-1]+step)/(x@x)
    weights = {'Last year': np.eye(1,n,n-1)[0], 'Historical mean':level,
               'Three-year mean':recent, 'Linear trend':level+x*(x[-1]+lead)/(x@x),
               'Damped trend':damped, 'Recent + damped':(recent+damped)/2}[method]
    return float(t.ppf(.90,n-2)*state['scatter']*np.sqrt(1+weights@weights))


def backtest(times):
    rows = []
    for size in range(MIN_TRAIN, len(times)):
        train = times.iloc[:size]
        for area in AREAS:
            state = fit(train[area])
            for h in range(1, min(CHECKED,len(times)-size)+1):
                target = size+h-1
                actual = float(times[area].iloc[target])
                for method in METHODS:
                    point = estimate(state,h,method)
                    error = point-actual
                    width = margin(state,h,method)
                    rows.append((area,int(train.index[-1]),int(times.index[target]),h,method,
                                 point,actual,error,abs(error),point-width,point+width,abs(error)<=width))
    return pd.DataFrame(rows,columns=['Area','Origin','Year','Lead','Method','Forecast_C',
                        'Observed_C','Error_C','Absolute_error_C','Lower_C','Upper_C','Inside'])


def scores(bt):
    # Each lead has equal weight, then 50% city and 50% mean across the three districts.
    by = bt.groupby(['Method','Lead','Area']).Absolute_error_C.mean().unstack()
    by['Balanced_MAE_C'] = (by.Kigali+by[DISTRICTS].mean(axis=1))/2
    board = by.groupby('Method').mean().sort_values('Balanced_MAE_C',kind='stable')
    return board.reset_index()


def train_forecast(data, years=10, models=MODELS, results=RESULTS):
    if isinstance(years,bool) or not isinstance(years,Integral) or years < 1:
        raise ValueError('Specify a positive number of future years.')
    times = annual_samples(data)
    last = int(times.index[-1])
    if last + years > 9999:
        raise ValueError('Select a four-digit end year.')
    bt = backtest(times)
    board = scores(bt)
    best = board.Method.iat[0]
    chosen = bt[bt.Method==best]
    summary = chosen.groupby(['Area','Lead'],as_index=False).agg(
        Trials=('Year','size'), MAE_C=('Absolute_error_C','mean'),
        RMSE_C=('Error_C',lambda e: np.sqrt(np.mean(e**2))),
        Bias_C=('Error_C','mean'),Inside_fraction=('Inside','mean'))
    model = dict(method=best, origin=last, first=int(times.index[0]), end=last+int(years),
                 target='Mean dry-season land surface temperature of sampled sites',
                 unit='°C', damping=DAMPING, checked_leads=CHECKED,
                 states={area:fit(times[area]) for area in AREAS},
                 skill=summary.to_dict('records'), rows=len(data))
    results, models = Path(results), Path(models)
    for folder in [models, results]:
        folder.mkdir(exist_ok=True,parents=True)
    hist = times.rename_axis(columns='Area').stack().rename('Observed_C').reset_index()
    hist.to_csv(results/'forecast_history.csv',index=False)
    bt.to_csv(results/'forecast_trials.csv',index=False)
    board.to_csv(results/'forecast_comparison.csv',index=False)
    summary.to_csv(results/'forecast_errors.csv',index=False)
    table(model).to_csv(results/'forecasts.csv',index=False)
    model['history_sha256'] = hashlib.sha256((results/'forecast_history.csv').read_bytes()).hexdigest()
    joblib.dump(model,models/'forecast.joblib',compress=3)
    with (models/'forecast.pkl').open('wb') as f:
        pickle.dump(model,f,protocol=4)
    (models/'forecast.json').write_text(json.dumps(model,ensure_ascii=False,indent=2,allow_nan=False),
                                        encoding='utf-8')
    load.cache_clear()
    return model


@lru_cache(maxsize=1)
def load():
    # The app uses plain JSON, never deserializing user-supplied pickles.
    model = json.loads((MODELS/'forecast.json').read_text(encoding='utf-8'))
    if model['damping'] != DAMPING or model['history_sha256'] != hashlib.sha256(
            (RESULTS/'forecast_history.csv').read_bytes()).hexdigest():
        raise ValueError('Forecast model and history differ. Run train_forecast.py again.')
    return model


def forecast(year, area='Kigali', model=None):
    obj = load() if model is None else model
    first = obj['origin']+1
    if isinstance(year,bool) or not isinstance(year,Integral) or not first <= year <= obj['end']:
        raise ValueError(f"Choose a future year from {first} through {obj['end']}.")
    if area not in AREAS:
        raise ValueError('Area must be Kigali, Gasabo, Kicukiro or Nyarugenge.')
    h = int(year)-obj['origin']
    state = obj['states'][area]
    point = estimate(state,h,obj['method'])
    width = margin(state,h,obj['method'])
    test = next((row for row in obj['skill'] if row['Area']==area and row['Lead']==h),None)
    return dict(Area=area, Year=int(year), Origin=obj['origin'], Lead=h, Method=obj['method'],
                Target=obj['target'], Forecast_C=point, Lower_C=point-width, Upper_C=point+width,
                Range_type='Approximate 80% model range, uncalibrated',
                Last_observed_C=state['last'], Change_C=point-state['last'],
                Status='Backtested horizon' if test else 'Exploratory extrapolation',
                Trials=int(test['Trials']) if test else 0, MAE_C=float(test['MAE_C']) if test else None)


def table(model=None):
    obj = load() if model is None else model
    return pd.DataFrame([forecast(y,a,obj) for y in range(obj['origin']+1,obj['end']+1)
                         for a in AREAS])
