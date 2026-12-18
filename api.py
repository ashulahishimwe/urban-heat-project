"""Optional REST interface. The Streamlit app works independently."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel,ConfigDict
from kigali_heat.service import predict,summary
from kigali_heat.forecast import forecast,table

app=FastAPI(title='Kigali surface heat',version='1.1')

class Site(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    Year:int
    Latitude:float
    Longitude:float
    NDVI:float
    NDBI:float
    NDWI:float
    Elevation:float
    Slope:float

@app.get('/')
def home():
    return {'model':summary()['model'],'target':'Land surface temperature (°C)'}

@app.post('/predict')
def score(site:Site):
    try:
        return predict(site.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=422,detail=str(e)) from e

@app.get('/forecast')
def outlook(year:int,area:str='Kigali'):
    """Forecast an annual dry-season sample mean in Kigali or one district."""
    try:
        return forecast(year,area)
    except ValueError as e:
        raise HTTPException(status_code=422,detail=str(e)) from e

@app.get('/forecasts')
def all_forecasts():
    """All available years, districts, approximate ranges and backtest counts."""
    import json
    return json.loads(table().to_json(orient='records'))
