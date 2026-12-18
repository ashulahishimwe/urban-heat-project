# Kigali Heat Atlas

**Forecast future dry-season surface heat** for Kigali, Gasabo, Kicukiro and Nyarugenge. Start with any year from 2027 to 2036. Historical checks cover one to five years ahead. Later years are exploratory. Open [FORECASTS.md](FORECASTS.md) to extend the window or add another season.

![Kigali historical and forecast means](results/forecast.png)

You can also estimate dry-season land surface temperature (LST) in Kigali, inspect measured sample hotspots, and compare a hypothetical greening scenario. The Streamlit app runs locally with the exported model. There is no external database, map key, API server or path configuration to set up.

![Dashboard preview](docs/dashboard.png)

## Start on Windows

1. Extract the entire archive into one folder. Open that folder. The root contains `app.py`, this README, and `Run_Kigali.bat`.
2. With **64-bit Python 3.11** and the Windows Python launcher installed, double-click **Run_Kigali.bat**. The first run creates a local virtual environment and downloads packages. Subsequent launches reuse it.
3. Open http://localhost:8501 if the browser does not open automatically. Keep the terminal open while using the app. Press Ctrl+C to stop it.

For a manual start in Windows PowerShell from the extracted folder, use the following commands. No activation or directory edits are needed.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux, use Python 3.11.

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## Using the dashboard

- **Forecast** opens first. Choose an area and future year to view the average, approximate range, difference from the last observed year and district map. Download the full outlook and compare six forecasting methods.
- **Prediction** starts with a real sampled location. Pick a year, district and starting point, or enter Kigali coordinates. Manual coordinates initially use the nearest observation for land cover and terrain. Review the distance and edit the values if necessary. Coordinates alone cannot recover actual satellite indices.
- **Test a greener site** raises NDVI by an absolute index increment. The local comparison uses the 300 nearest district records by squared differences in latitude/0.04°, longitude/0.04°, elevation/120 m and NDVI/0.20. It adjusts NDBI and NDWI with separate local slopes and limits changes to observed index ranges. No tree counts, canopy percentage or causal cooling effect can be inferred.
- **Heat map** filters observed samples. Hover, zoom, review the top sites and download the filtered CSV. All-district trends remain visible for context.
- **Model results** provides test diagnostics, permutation importance and the full development ranking.
- **Saved scenarios** stores comparisons for your current session. Export the CSV before refreshing. The app uses a random session token in SQLite. Anyone with access to the database file could read its contents. Avoid sensitive information.

The app creates a SQLite catalogue in the operating system's temporary directory under `kigali_heat_v1/heat.sqlite3` on first use. It reads observations into the prediction workflow and writes a comparison only when Save is selected. A new initialization removes scenarios older than one day. An optional `KIGALI_DB` environment variable chooses a writable SQLite path. Use a persistent database and user authentication for longer-term, multi-user records.

## Evidence and interpretation

The full CSV has 10,918 rows, including 212 readings at or above 39 °C and one at or below 20 °C. All passed the quality checks. The revised workflow keeps Celsius units, including in the API. The problem statement describes a 30 m dry-season source. The CSV does not identify sensors, exact acquisition dates, scene IDs or masks. The map shows sample points only. LST differs from air temperature, medical heat risk and an urban-minus-rural heat island intensity.

The forecast model is separate from the site estimator. The following results concern individual sites only. The 15 PyCaret models include a training-mean reference. The initial winner was Huber regression. We compared 15 variants of that model on four expanding annual folds. All transformations fit using previous years only. The winning specification omits Year, retaining seven source predictors and five interactions or nonlinear terms. Year selects observations in the app. An identical land-cover and terrain scenario returns the same result across years.

| Evaluation | Result |
| --- | ---: |
| Development rows through 2025 | 9,922 |
| Initial / refined mean validation RMSE | 2.229 / 2.108 °C |
| 2026 independent test | 996 sites |
| Test MAE / RMSE | 1.623 / 2.033 °C |
| Test R² / mean signed error | 0.473 / −0.462 °C |
| High-site recall / precision | 20.9% / 68.1% |

The lower and high band limits are the development median and 90th percentile (33.0029 and 36.8422 °C). These are empirical surface-temperature bands. The model missed 178 of 225 hot test sites. Use observations and field checks to review priorities. After testing, the final model was refitted on all 11 years. Test results refer to the separate validation model.

## Reproduce the analysis

The notebook contains executed outputs. Keep it beside `kigali_heat/` and `data/` when rerunning. For training, install the larger requirements file into the same Python 3.11 environment. In PowerShell use the following commands. On Linux or macOS replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-train.txt
.\.venv\Scripts\python.exe -m jupyterlab Kigali_UHI_Workflow.ipynb
```

Use Run All in a fresh Python 3.11 kernel, or run the CLI below. Stop Streamlit first. Both paths replace the saved model and evaluation outputs. The CLI also regenerates the design matrix. After a notebook rerun, use `python export_features.py` in that environment to update that optional CSV. Restart the app to clear cached data.

```powershell
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe -m pytest -q
```

Validation and regression tests are tied to the delivered data snapshot. The report, business interpretation and thresholds should be reviewed before using another dataset. The seed is 123. Numerically small variation across platforms is possible.

## Project files

| Path | Purpose |
| --- | --- |
| `data/` | Source CSV, district polygons and original boundary metadata |
| `kigali_heat/` | Cleaning, spatial matching, feature derivation, PyCaret comparison, refinement, plots, inference and SQLite |
| `models/final_1st_model.joblib` and `.pkl` | Equivalent fitted pipelines with feature derivation, scaling and regression |
| `train_forecast.py`, `kigali_heat/forecast.py` | Train only the time-series model and generate future estimates |
| `models/forecast.json`, `.joblib`, `.pkl` | Equivalent fitted time-series states |
| `results/forecast*.csv` | Annual observations, future estimates, comparison and historical checks |
| `models/validation.joblib` | Fit through 2025 for reproducing the independent test |
| `results/clean.csv`, `selected_features.csv` | Clean observations and pre-scaling model matrix. Sample_ID is 1-based. Exclude Sample_ID and target LST from predictors. |
| `results/leaderboard.csv`, `folds.csv`, `tuning.csv` | 15 models, 60 model-year scores and 15 refinement variants |
| `results/holdout.csv`, `spatial.csv`, `diagnostics.csv`, `importance.csv` | Test predictions, longitude-band checks, subgroup errors and raw-field permutation importance |
| `results/` | Also contains PNG figures, descriptive tables, hotspot extracts, hashes, audit and metrics |
| `docs/` | Supplied project brief and reference photo, dashboard screenshots, report source and typeface license |
| `dist/` | Installable wheel with inference code, model and data assets |
| `tests/` | Automated regression, API, UI and database checks |
| `Kigali_UHI_Report.pdf` | Eight-page report including forecasts on pages 7–8 |
| `Kigali_UHI_Workflow.ipynb` | Executed end-to-end notebook |

The two final model files replace the earlier duplicate exports. They are compact because the winner is a linear Huber model. Load only trusted pickle or joblib files. The original absolute Windows paths, temporary files, cached bytecode and editor settings are excluded.

## Python package and optional API

The source package is importable directly from this folder. For use outside it, install the supplied wheel with Python 3.11. Use a separate environment if you want to isolate that copy.

```bash
python -m pip install dist/kigali_surface_heat-1.1.0-py3-none-any.whl
```

```python
from kigali_heat.service import predict
site = dict(Year=2026, Latitude=-1.9441, Longitude=30.0619,
            NDVI=0.45, NDBI=-0.06, NDWI=-0.51, Elevation=1500, Slope=5)
print(predict(site))
```

For the optional REST API, install the training requirements and run `python -m uvicorn api:app --host 127.0.0.1 --port 8000`. Visit http://127.0.0.1:8000/docs to exercise GET /forecast, GET /forecasts and POST /predict. Supply the same eight fields as the example. The app works without this service.

## Deployment and handover

For a Python host choose Python 3.11, install `requirements.txt` and set `app.py` as the Streamlit entry point. Include all source, data, model and results folders. The app uses local storage, so hosted instances may lose saved scenarios on restart. Review data redistribution permissions and the original documents in docs before publishing. No online instance or repository was created.

For a container host, the supplied Dockerfile exposes port 8501. Run locally with these commands.

```bash
docker build -t kigali-heat .
docker run --rm -p 8501:8501 kigali-heat
```

To rebuild the wheel after retraining, run `python -m pip install build` and `python -m build --wheel` from the project root. To render the report snapshot, install `reportlab==4.4.10` and run `python docs/build_report.py`. Its written interpretation applies to the delivered analysis.

## Data attribution and assumptions

The Kigali UHI project supplied the CSV and problem statement. Year is a whole number, latitude and longitude are decimal degrees, elevation is interpreted as metres, slope as degrees, and NDVI, NDBI and NDWI as normalized indices between −1 and 1. The exact spectral formulas were not supplied. The three district polygons are an extract of Open Data Rwanda via [geoBoundaries gbOpen RWA ADM2](https://www.geoboundaries.org/api/current/gbOpen/RWA/ADM2/), representing 2012, ID RWA-ADM2-39286606, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The app simplifies outlines for display. Matching uses the full polygons. The data directory includes the snapshot URL. The included Inter font is distributed under the license in docs/fonts/OFL.txt.

Reference documentation covers [PyCaret regression](https://pycaret.readthedocs.io/en/latest/api/regression.html) and [Streamlit deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).
