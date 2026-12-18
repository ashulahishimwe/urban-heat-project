"""Run from the project root with Python 3.11 and requirements-train.txt."""
import os
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
from kigali_heat.data import clean
from kigali_heat.eda import summarize
from kigali_heat.benchmark import benchmark
from kigali_heat.evaluate import evaluate
from kigali_heat.charts import describe, diagnose

def train():
    data,audit=clean()
    print(audit,flush=True)
    summarize(data,audit)
    board,estimators=benchmark(data)
    info=evaluate(data,board,estimators)
    describe(data)
    diagnose()
    from export_features import export
    export()
    from kigali_heat.forecast import train_forecast
    train_forecast(data)
    from kigali_heat.charts import forecast_chart
    forecast_chart()
    print(info['holdout'])
    return info

if __name__=='__main__':
    train()
