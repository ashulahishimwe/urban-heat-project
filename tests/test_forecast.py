"""Temporal correctness, deployment and usability tests for the forecast release."""
import json
import pickle
import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from api import app
from kigali_heat.data import RESULTS, MODELS
from kigali_heat.forecast import (AREAS, METHODS, annual_samples, backtest, load, forecast,
                                  fit, estimate, table, train_forecast, extra_years)

data = pd.read_csv(RESULTS/'clean.csv')


def test_calendar_and_target():
    y=annual_samples(data)
    assert y.shape==(11,4)
    assert y.index.tolist()==list(range(2016,2027))
    np.testing.assert_allclose(y.Kigali,pd.read_csv(RESULTS/'annual.csv')['mean'])
    with pytest.raises(ValueError):
        annual_samples(data[~((data.Year==2020)&(data.District=='Gasabo'))])


def test_no_future_data_in_backtest():
    panel=annual_samples(data)
    base=backtest(panel)
    assert (base.Origin+base.Lead==base.Year).all()
    assert base.Origin.min()==2020 and base.Year.max()==2026
    assert len(base)==len(AREAS)*len(METHODS)*20
    altered=panel.copy()
    altered.loc[2024:]+=10
    mask=base.Origin<2024
    np.testing.assert_allclose(base[mask].Forecast_C,backtest(altered)[mask].Forecast_C)
    assert base[(base.Origin==2023)&(base.Lead==3)].Year.eq(2026).all()


def test_export_and_extensions(tmp_path):
    model=load()
    with (MODELS/'forecast.pkl').open('rb') as f:
        assert pickle.load(f)==joblib.load(MODELS/'forecast.joblib')==model
    saved=pd.read_csv(RESULTS/'forecasts.csv')
    pd.testing.assert_frame_equal(saved,table(),check_dtype=False)
    assert len(saved)==40 and saved.Year.min()==2027 and saved.Year.max()==2036
    assert saved.Forecast_C.between(saved.Lower_C,saved.Upper_C).all()
    assert model['method']==pd.read_csv(RESULTS/'forecast_comparison.csv').iloc[0].Method
    long=train_forecast(data,years=16,models=tmp_path,results=tmp_path)
    assert forecast(2042,model=long)['Trials']==0
    assert forecast(2029,model=long)['Forecast_C']==pytest.approx(forecast(2029)['Forecast_C'])


def test_forecast_values():
    obj=load()
    assert obj['method']=='Recent + damped'
    assert forecast(2027)['Forecast_C']==pytest.approx(33.753364)
    assert forecast(2029,'Kicukiro')['Forecast_C']==pytest.approx(34.80519)
    for i in range(1,11):
        f=forecast(2026+i)
        assert f['Lead']==i and f['Trials']==(7-i if i<=5 else 0)
        assert (f['MAE_C'] is None)==(i>5)
    for bad in [2026,2037,2027.8,True,'2030']:
        with pytest.raises(ValueError):
            forecast(bad)
    with pytest.raises(ValueError):
        forecast(2027,'Unknown')
    state=fit([30,31,32,33,34])
    assert estimate(state,3,'Linear trend')==pytest.approx(37)
    assert estimate(state,3,'Damped trend')==pytest.approx(34+.75+.75**2+.75**3)


def test_new_season(tmp_path):
    # Synthetic fixture used only to exercise a calendar rollover.
    mock=data[data.Year==2026].copy()
    mock.Year=2027
    path=tmp_path/'example.csv'
    mock.to_csv(path,index=False)
    d=extra_years(data,path)
    model=train_forecast(d,years=10,models=tmp_path,results=tmp_path)
    assert model['origin']==2027 and model['end']==2037
    assert forecast(2028,model=model)['Lead']==1
    with pytest.raises(ValueError):
        forecast(2027,model=model)
    mock.Year=2029
    mock.to_csv(path,index=False)
    with pytest.raises(ValueError):
        extra_years(data,path)


def test_forecast_api():
    with TestClient(app) as client:
        resp=client.get('/forecast?year=2030&area=Gasabo')
        assert resp.json()==forecast(2030,'Gasabo')
        assert client.get('/forecast?year=2026').status_code==422
        assert client.get('/forecast?year=2029&area=unknown').status_code==422
        result=client.get('/forecasts').json()
        assert len(result)==40 and result[-1]['MAE_C'] is None


def test_forecast_controls(tmp_path,monkeypatch):
    monkeypatch.setenv('KIGALI_DB',str(tmp_path/'forecast_ui.sqlite3'))
    page=AppTest.from_file('app.py',default_timeout=40).run()
    assert not page.exception and page.radio[0].value=='Forecast'
    assert len(page.dataframe[0].value)==10
    page.selectbox[0].set_value('Nyarugenge').run()
    page.selectbox[1].set_value(2030).run()
    assert not page.exception and any('32.7' in x.value for x in page.markdown)
    page.selectbox[1].set_value(2036).run()
    assert not page.exception and any('Exploratory only' in x.value for x in page.markdown)
