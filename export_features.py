"""Save the selected pre-scaling design matrix and response in source order."""
from kigali_heat.data import RESULTS
from kigali_heat.service import estimator
import pandas as pd

def export():
    d=pd.read_csv(RESULTS/'clean.csv')
    x=estimator().named_steps['derive'].transform(d)
    x.insert(0,'Sample_ID',range(1,len(x)+1))
    x['LST']=d.LST
    x.to_csv(RESULTS/'selected_features.csv',index=False)

if __name__=='__main__':
    export()
