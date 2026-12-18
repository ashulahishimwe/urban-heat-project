# Forecasts for future dry seasons

Run the dashboard as described in README.md. **Forecast** opens first. Choose a year and area in the sidebar. The map shows three district averages for that year. The chart shows the selected area's history and outlook. Download the CSV to get the estimates, model ranges and trial counts. Open the comparison panel for the six methods and their historical errors.

## Choosing a year

The supplied model uses data through 2026 and shows 2027–2036. The initial year advances when new observations arrive. No future vegetation, elevation or weather inputs are required. The first five horizons have historical checks. The rest are exploratory projections. They are unsuitable as stand-alone evidence for an investment or a long-term climate trend.

The original **Prediction** workspace estimates a site under specified land-cover and terrain conditions. Its year control selects real samples only. The separate **Forecast** workspace estimates future averages of comparable dry-season satellite samples. The ten-year outlook is not a daily weather service. Air temperature, exposure, heat waves and individual future street hotspots are outside this target.

## How the model works

1. Calculate one annual sample mean each for Kigali, Gasabo, Kicukiro and Nyarugenge. Within a year Kigali weights every sample equally. This can differ from an equal-weight average of districts. Changing locations can affect observed differences between years.
2. Use the first five years as the initial training window. Forecast one to five years ahead wherever a later observation exists. Extend the training window by a year and repeat. Each method uses only observations available at its origin.
3. Compare six methods. The last-year forecast repeats the most recent observation. The historical and three-year means estimate a constant level. Linear regression extends the full trend. A damped trend extends the fitted line with smaller steps. The final candidate averages the three-year mean and damped trend equally.
4. Average absolute errors within area and horizon. Give each horizon equal weight. Give the city half of the score and the average of the three districts the other half. The lowest overall score wins. Refit that method using all available observations for each area.
5. Export the fitted states and compute new values by horizon, without supplying any future satellite observations.

For the delivered data, the combined method scores 0.961 °C against 0.975 °C for the three-year mean and 1.031 °C for the last-year baseline. The difference from the three-year mean is small. Model choice and reporting used the same historical trials. These scores describe a retrospective comparison, not an independent future test. The 15 PyCaret regressors and their 2026 site test answer a different question.

If the fitted annual trend ends at value L with slope b, the damped estimate at lead h is L + b × (0.75 + 0.75² + … + 0.75ʰ). The selected model averages this with the last three observed annual means. The 75% factor is an assumption that limits extrapolation. It makes the outlook level off even when annual readings fluctuate.

### Reading uncertainty

The approximate 80% model range uses the fitted linear trend's annual residual standard deviation s, forecast weights w and a Student t multiplier. Its half-width is t(0.90, n−2) × s × sqrt(1 + sum(w²)), where n is the number of annual observations. This is a working approximation for independent annual deviations with stable variation. It does not account for model selection, structural shifts, climate scenarios or future changes in land cover, sampling and sensors. The 80% label is nominal and does not guarantee observed coverage. The CSV reports range inclusion in historical checks. More data are needed to assess calibration.

The initial series has only 11 dry seasons. There are six, five, four, three and two historical checks per area for leads of one through five respectively. Checks overlap in time. The three districts share weather and are not independent repetitions. Beyond five years, historical error fields are blank. Review these outputs when each new season is available.

## Refit or extend the outlook

Stop the app before running these commands. They use the same Python 3.11 environment as the dashboard and leave the original site model files unchanged.

To refresh the standard ten-year outlook from the supplied clean observations, run the following in PowerShell from the extracted folder.

```powershell
.\.venv\Scripts\python.exe train_forecast.py
```

To show a different number of future seasons, change the number after `--years`. With data through 2026, a 14-year window reaches 2040. Longer horizons remain exploratory.

```powershell
.\.venv\Scripts\python.exe train_forecast.py --years 14
```

To add a new complete dry season, supply a CSV with columns `Year,Latitude,Longitude,LST`. Use decimal degrees and degrees Celsius. Include all additional years after 2026 in one file, in consecutive years with all three districts represented. Include one record per year and location. Use the same season, satellite processing and sampling design. Check representativeness, cloud masking and temperature quality before appending. The code checks numeric ranges, coordinates, duplicates and district coverage. It cannot verify seasonal comparability.

```powershell
.\.venv\Scripts\python.exe train_forecast.py --append data/new_seasons.csv --years 10
```

Restart the app. Each run starts from the original clean data. Keep the additional CSV for subsequent updates. The original site tools, report, notebook outputs, static chart and release tests describe the delivered snapshot. The dashboard, API and forecast CSVs use the refreshed model after restart. Training the full project or running the full notebook restores the ten-year forecast from the original data. Reapply your options if needed.

## Files and integration

- `models/forecast.json` contains the fitted states used by the app. The equivalent `.joblib` and `.pkl` files can be passed to the forecast function as its model argument. Load only trusted files.
- `results/forecasts.csv` contains one row per future year and area. Temperature fields use °C. Change is relative to the last observed area mean, not the preceding forecast.
- `results/forecast_history.csv` contains the annual inputs. `forecast_trials.csv` contains every comparison. `forecast_errors.csv` reports the selected method's errors by horizon. `forecast_comparison.csv` ranks all methods.
- The Python function below and the optional REST endpoints use the same forecasts. GET /forecast?year=2030&area=Kicukiro returns one record. GET /forecasts returns all records.

```python
from kigali_heat.forecast import forecast, table
print(forecast(2030, "Kicukiro"))
print(table().pivot(index="Year", columns="Area", values="Forecast_C"))
```
