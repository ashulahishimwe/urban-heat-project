"""Benchmark each candidate with PyCaret over identical expanding-year folds."""
import numpy as np
import pandas as pd
from sklearn.model_selection import BaseCrossValidator
from .data import RESULTS, features, clean

SEED = 123
YEARS = (2022,2023,2024,2025)
CANDIDATES = {
 'dummy':'Mean baseline', 'lr':'Linear regression', 'ridge':'Ridge',
 'lasso':'Lasso', 'en':'Elastic net', 'br':'Bayesian ridge',
 'huber':'Huber', 'knn':'K-nearest neighbors', 'dt':'Decision tree',
 'ada':'AdaBoost', 'lightgbm':'LightGBM', 'gbr':'Gradient boosting',
 'et':'Extra Trees', 'rf':'Random forest', 'svm':'Support vector regression'
}

class ByYear(BaseCrossValidator):
    def __init__(self, years):
        self.years = np.asarray(years)
    def get_n_splits(self, X=None, y=None, groups=None):
        return len(YEARS)
    def split(self, X, y=None, groups=None):
        assert len(X) == len(self.years)
        for year in YEARS:
            yield np.where(self.years < year)[0], np.where(self.years == year)[0]

def benchmark(d):
    from pycaret.regression import RegressionExperiment
    exp = RegressionExperiment()
    # No target-dependent filtering or preprocessing before the splits.
    frame = features(d).assign(LST=d.LST)
    dev = frame[frame.Year < 2026].reset_index(drop=True)
    test = frame[frame.Year == 2026].reset_index(drop=True)
    cv = ByYear(dev.Year)
    exp.setup(data=dev, test_data=test, target='LST', index=False,
              session_id=SEED, fold_strategy=cv, data_split_shuffle=False,
              normalize=True, imputation_type=None, n_jobs=1, memory=False,
              html=False, verbose=False, system_log=False)
    assert np.array_equal(exp.get_config('X_train').Year.values,dev.Year.values)
    models, records = {}, []
    for key,name in CANDIDATES.items():
        kwargs = {'verbosity':-1} if key=='lightgbm' else {}
        models[key] = exp.create_model(key, fold=cv, round=7, verbose=False, **kwargs)
        scores = exp.pull().iloc[:len(YEARS)]
        if len(scores)!=len(YEARS) or not scores.RMSE.gt(0).all():
            raise RuntimeError(f'Incomplete validation for {key}')
        for year,(_,row) in zip(YEARS,scores.iterrows()):
            records.append(dict(ID=key,Model=name,Year=year,MAE=row.MAE,RMSE=row.RMSE,R2=row.R2))
        print(name, 'RMSE',round(scores.RMSE.mean(),4),flush=True)
    folds = pd.DataFrame(records)
    board = folds.groupby(['ID','Model'],as_index=False).agg(
        RMSE=('RMSE','mean'),MAE=('MAE','mean'),R2=('R2','mean'),
        SD=('RMSE','std')).sort_values('RMSE').reset_index(drop=True)
    folds.to_csv(RESULTS/'folds.csv',index=False)
    board.to_csv(RESULTS/'leaderboard.csv',index=False)
    return board, models
