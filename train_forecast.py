"""Refresh only the forward forecasts. Does not replace the site models or observations."""
import argparse
import pandas as pd
from kigali_heat.data import RESULTS
from kigali_heat.forecast import train_forecast, extra_years, table

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--years',type=int,default=10,help='Number of future years. Beyond five is exploratory.')
    p.add_argument('--append',help='CSV with all complete additional seasons after the original data.')
    args = p.parse_args()
    data = pd.read_csv(RESULTS/'clean.csv')
    if args.append:
        data = extra_years(data,args.append)
    model = train_forecast(data,args.years)
    print('Selected',model['method'],'through',model['origin'])
    print(table(model).pivot(index='Year',columns='Area',values='Forecast_C').round(2))
