"""Refinement, time and spatial diagnostics, and portable inference exports."""
import hashlib
import json
import pickle
import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler,FunctionTransformer
from .benchmark import ByYear, CANDIDATES, SEED, YEARS
from .data import RAW, RESULTS, SOURCE, MODELS, features

def pipeline(est, mode='full'):
    return Pipeline([('derive', FunctionTransformer(features,kw_args={'mode':mode})),
                     ('scale',StandardScaler()), ('regressor',clone(est))])

def metrics(y, pred):
    return dict(n=len(y),RMSE=float(np.sqrt(mean_squared_error(y,pred))),
                MAE=float(mean_absolute_error(y,pred)),R2=float(r2_score(y,pred)),
                Bias=float(np.mean(np.asarray(pred)-np.asarray(y))))

def predict_cv(pipe,d,splits):
    rows=[]
    for a,b in splits:
        train, val = d.iloc[a],d.iloc[b]
        p=clone(pipe).fit(train[RAW],train.LST).predict(val[RAW])
        rows.append(metrics(val.LST,p))
    return pd.DataFrame(rows)

def refine(dev,board,models):
    key=board.iloc[0].ID
    base=models[key]
    configs={'PyCaret settings':pipeline(base), 'Raw inputs':pipeline(base,'raw'),
             'Without year':pipeline(base,'no_year')}
    search = {
        'huber':[dict(epsilon=e,alpha=a,max_iter=500) for e in [1.15,1.5,2.0] for a in [.01,10]],
        'svm':[dict(C=c,gamma=g) for c in [1,5,12] for g in [.01,.04]],
        'ridge':[dict(alpha=a) for a in [1,10,100,500]],
        'et':[dict(min_samples_leaf=m,max_features=.8) for m in [4,12,25]],
        'rf':[dict(min_samples_leaf=m,max_features=.75) for m in [4,12,25]],
        'lightgbm':[dict(num_leaves=l,learning_rate=r) for l in [8,16] for r in [.04,.08]],
        'gbr':[dict(max_depth=m,learning_rate=.05,n_estimators=150) for m in [2,4]],
    }
    for params in search.get(key,[]):
        configs[str(params)] = pipeline(clone(base).set_params(**params))
    if key in ['huber','lr','br','ridge','svm','en','lasso']:
        for mode in ['extended','terrain']:
            for params in ([dict(max_iter=500,epsilon=e,alpha=1.) for e in [1.2,1.5,2.0]]
                           if key=='huber' else [{}]):
                configs[mode+' '+str(params)] = pipeline(clone(base).set_params(**params),mode)
    splits=list(ByYear(dev.Year).split(dev))
    rows=[]
    for label,pipe in configs.items():
        scores=predict_cv(pipe,dev,splits)
        rows.append(dict(Variant=label, RMSE=scores.RMSE.mean(), MAE=scores.MAE.mean(),
                         **{str(y):r for y,r in zip(YEARS,scores.RMSE)}))
    tuning=pd.DataFrame(rows).sort_values('RMSE',kind='stable')
    tuning.to_csv(RESULTS/'tuning.csv',index=False)
    best=tuning.iloc[0]
    print('Selected',key,best.Variant,best.RMSE,flush=True)
    return configs[best.Variant], best

def evaluate(d,board,models):
    dev=d.loc[d.Year<2026].reset_index(drop=True)
    test=d.loc[d.Year==2026].reset_index(drop=True).copy()
    pipe,best=refine(dev,board,models)
    # Test generalisation to geographic bands in the development years.
    groups=pd.qcut(dev.Longitude,5,labels=False)
    splits=[(np.flatnonzero(groups!=i),np.flatnonzero(groups==i)) for i in range(5)]
    spatial=predict_cv(pipe,dev,splits)
    spatial.insert(0,'West_to_east',range(1,6))
    spatial.to_csv(RESULTS/'spatial.csv',index=False)
    pipe.fit(dev[RAW],dev.LST)
    test['Prediction']=pipe.predict(test[RAW])
    test['Error']=test.Prediction-test.LST
    test.to_csv(RESULTS/'holdout.csv',index=False)
    cutoff=float(dev.LST.quantile(.9))
    groups={'All 2026':test,**dict(list(test.groupby('District'))),
            'Hot observations':test[test.LST>=cutoff], 'Below threshold':test[test.LST<cutoff]}
    sub=pd.DataFrame([dict(Group=k,**metrics(g.LST,g.Prediction)) for k,g in groups.items()])
    sub.to_csv(RESULTS/'diagnostics.csv',index=False)
    imp=permutation_importance(pipe,test[RAW],test.LST,scoring='neg_root_mean_squared_error',
                               n_repeats=12,random_state=SEED,n_jobs=1)
    pd.DataFrame({'Feature':RAW,'Increase':imp.importances_mean,'SD':imp.importances_std}).sort_values(
        'Increase',ascending=False).to_csv(RESULTS/'importance.csv',index=False)
    yhot=test.LST>=cutoff
    phot=test.Prediction>=cutoff
    info=dict(model=board.iloc[0].Model,variant=str(best.Variant),cv_rmse=float(best.RMSE),
              development=len(dev),holdout=metrics(test.LST,test.Prediction),
              baseline=metrics(test.LST,np.full(len(test),dev.LST.mean())),
              p90_abs_error=float(test.Error.abs().quantile(.9)),
              thresholds=[float(dev.LST.median()),cutoff],
              hot=dict(actual=int(yhot.sum()),predicted=int(phot.sum()),true_positive=int((yhot&phot).sum())),
              training_rows=len(d),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              bounds={c:[float(d[c].min()),float(d[c].max())] for c in RAW})
    MODELS.mkdir(exist_ok=True)
    joblib.dump(pipe,MODELS/'validation.joblib',compress=3)
    deployed=clone(pipe).fit(d[RAW],d.LST)
    joblib.dump(deployed,MODELS/'final_1st_model.joblib',compress=3)
    with (MODELS/'final_1st_model.pkl').open('wb') as f:
        pickle.dump(deployed,f,protocol=5)
    for path in MODELS.glob('final_1st_model.*'):
        np.testing.assert_allclose(joblib.load(path).predict(test[RAW]),deployed.predict(test[RAW]))
    info['model_sha256']=hashlib.sha256((MODELS/'final_1st_model.joblib').read_bytes()).hexdigest()
    (RESULTS/'metrics.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    return info
