import json, pickle, joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from api import app
from kigali_heat.data import RAW, RESULTS, MODELS, clean, features
from kigali_heat.benchmark import ByYear
from kigali_heat.service import predict,greener,band,summary,estimator
from kigali_heat import store

d,a=clean()
site=d.iloc[0][RAW].to_dict()

def test_audit():
    assert a==json.loads((RESULTS/'audit.json').read_text())
    assert len(d)==10918 and a['unassigned']==0 and a['previously_excluded']==213
    assert d.LST.max()>43 and not d.duplicated().any()

def test_date_splits():
    train=d[d.Year<2026].reset_index(drop=True)
    for i,j in ByYear(train.Year).split(train):
        assert train.Year.iloc[i].max()<train.Year.iloc[j].min()<2026
    assert 'LST' not in features(d) and 'Year' not in features(d,'no_year')

def test_models():
    folds=pd.read_csv(RESULTS/'folds.csv')
    assert folds.ID.nunique()==15 and len(folds)==60 and folds.RMSE.gt(0).all()
    assert pd.read_csv(RESULTS/'leaderboard.csv').iloc[0].Model==summary()['model']
    assert pd.read_csv(RESULTS/'tuning.csv').iloc[0].RMSE==pytest.approx(summary()['cv_rmse'])
    with (MODELS/'final_1st_model.pkl').open('rb') as stream:
        other=pickle.load(stream)
    output=estimator().predict(d[RAW])
    np.testing.assert_allclose(output,other.predict(d[RAW]))
    assert np.isfinite(output).all() and output.mean()>25

def test_test_set():
    t=pd.read_csv(RESULTS/'holdout.csv')
    assert len(t)==996 and t.Year.eq(2026).all()
    pred=joblib.load(MODELS/'validation.joblib').predict(t[RAW])
    np.testing.assert_allclose(t.Prediction,pred,atol=1e-6)
    assert np.abs(t.LST-pred).mean()==pytest.approx(summary()['holdout']['MAE'])
    assert ((t.LST>=summary()['thresholds'][1])&(t.Prediction>=summary()['thresholds'][1])).sum()==47

def test_scenarios():
    low,hi=summary()['thresholds']
    assert [band(low-.01),band(low),band(hi)]==['Lower','Elevated','High']
    assert greener(site,0,d)[1]==predict(site)
    assert greener(site,.1,d)[0]['NDVI']>site['NDVI']
    for change in [{'Latitude':0},{'Longitude':30.35},{'NDVI':1.5},{'NDWI':np.nan},{'Year':2028}]:
        with pytest.raises(ValueError):
            predict(dict(site,**change))

def test_db(tmp_path,monkeypatch):
    monkeypatch.setenv('KIGALI_DB',str(tmp_path/'test.db'))
    store.initialize()
    store.initialize()
    assert len(store.observations())==len(d)
    store.save('s1',site,greener(site,.1,d)[0])
    assert len(store.history('s1'))==1 and store.history('s2').empty
    store.clear('s1')
    assert store.history('s1').empty

def test_api():
    with TestClient(app) as client:
        assert client.get('/').status_code==200
        assert client.post('/predict',json=site).json()==predict(site)
        assert client.post('/predict',json=dict(site,NDWI=2)).status_code==422
        assert client.post('/predict',json={}).status_code==422

def test_ui(tmp_path,monkeypatch):
    monkeypatch.setenv('KIGALI_DB',str(tmp_path/'ui.db'))
    at=AppTest.from_file('app.py',default_timeout=45).run()
    assert not at.exception
    at.radio[0].set_value('Prediction').run()
    at.slider[0].set_value(.15).run()
    at.button[0].click().run()
    at.radio[0].set_value('Saved scenarios').run()
    assert not at.exception and len(at.dataframe[0].value)==1
    at.button[0].click().run()
    assert not at.exception and len(at.dataframe)==0
    at.radio[0].set_value('Heat map').run()
    at.checkbox[0].check().run()
    assert not at.exception and at.metric[0].value=='225'
    at.radio[0].set_value('Model results').run()
    assert not at.exception and len(at.dataframe)==3
    at.radio[0].set_value('Prediction').run()
    at.radio[1].set_value('Coordinates').run()
    assert len(at.number_input)>=2 and not at.exception
    at.number_input[0].set_value(0.).run()
    assert len(at.error)==1 and not at.exception
