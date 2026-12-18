"""Render the December 2026 analysis snapshot with ReportLab 4.4.10."""
from pathlib import Path
import csv,json
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as H
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader

root=Path(__file__).resolve().parents[1]
docs=root/'docs'
results=root/'results'
data=json.loads((results/'metrics.json').read_text())
if data['source_sha256']!='864f3c24f7669abde9288cb6b539be67ca8d7dec08f53590094a8b2a6d745e7c' or abs(data['holdout']['MAE']-1.6226201371)>.0001:
    raise ValueError('Update the written interpretation before issuing a report on new results.')
for key,file in [('R','Inter_400Regular'),('B','Inter_700Bold')]:
    pdfmetrics.registerFont(TTFont(key,str(docs/'fonts'/(file+'.ttf'))))
pdfmetrics.registerFontFamily('R',normal='R',bold='B')
w,h=A4
c=Canvas(str(root/'Kigali_UHI_Report.pdf'),pagesize=A4)
c.setTitle('Kigali Heat Atlas | Land surface temperature and forecasts, 2016–2036')
c.setAuthor('Kigali urban heat project')
ink='#153449';teal='#08766D';grey='#485F6F';rust='#A63F26';white='#FFFFFF'
L=42;W=w-2*L
def rect(x,y,width,height,color):
    c.setFillColor(H(color));c.rect(x,h-y-height,width,height,stroke=0,fill=1)
def txt(x,y,s,size=10,font='R',color=ink,right=False):
    c.setFillColor(H(color));c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,h-y,str(s))
def p(y,s,size=10.6,x=L,width=W,color=ink,lead=1.46):
    par=Paragraph(s,ParagraphStyle('copy',fontName='R',fontSize=size,leading=size*lead,textColor=H(color)))
    _,hh=par.wrap(width,1000)
    par.drawOn(c,x,h-y-hh);return y+hh
def image(y,path,width=W,x=L):
    img=ImageReader(str(path));iw,ih=img.getSize();height=width*ih/iw
    c.drawImage(img,x,h-y-height,width,height,mask='auto')
    return y+height
def head(i,section,title):
    rect(L,34,23,4,teal)
    txt(L+31,40,'KIGALI HEAT ATLAS     /     '+section.upper(),8.7,'B',teal)
    txt(w-L,40,('2016–2026' if i<7 else '2027–2036'),9,'B',grey,True)
    txt(L,86,title,23 if i!=8 else 20,'B')
    rect(L,792,W,.7,'#C8D9D6')
    txt(L,810,'URBAN ENVIRONMENT     /     KIGALI, RWANDA',8,'B',grey)
    txt(w-L,810,f'{i}   /   8',8.5,'B',teal,True)
def title(y,s):
    txt(L,y,s,14,'B')
def box(y,s,warn=False):
    text=Paragraph(s,ParagraphStyle('call',fontName='R',fontSize=10.3,leading=15.2,textColor=H(ink)))
    _,hh=text.wrap(W-30,800)
    rect(L,y,W,hh+22,'#FCF1E4' if warn else '#E8F5F2')
    rect(L,y,3,hh+22,rust if warn else teal)
    text.drawOn(c,L+14,h-y-hh-11)
    return y+hh+22
def table(y,headings,rows,widths,rh=22,sz=9.4,highlight=False):
    for i,r in enumerate([headings]+rows):
        bg=ink if not i else ('#DDF3EA' if i==1 and highlight else ('#EFF4F4' if i%2 else white))
        rect(L,y,W,rh,bg)
        x=L
        for j,(v,frac) in enumerate(zip(r,widths)):
            wid=W*frac
            assert pdfmetrics.stringWidth(str(v),'B',sz)<wid-10,(v,wid)
            txt(x+wid-9 if j else x+9,y+rh*.5+sz*.34,v,sz,'B' if not i or (highlight and i==1) else 'R',white if not i else ink,j!=0)
            x+=wid
        y+=rh
    return y
def end(y):
    print(c.getPageNumber(),round(y));assert y<=784
    c.showPage()
head(1,'Findings','Where is Kigali’s surface hottest?')
y=p(106,'In the 2026 dry-season sample, <b>Kicukiro had the highest share of hot sites</b>. Gasabo had the largest number because it contributed almost three times as many observations. Both measures matter when choosing where to inspect first.',11.4)
y=image(y+15,results/'district_map.png')
y=p(y+5,'Observed points only. District outlines use the 2012 Open Data Rwanda boundaries via geoBoundaries. Gaps between points have no measured temperature in this sample.',9.1,color=grey)
title(y+30,'High-temperature sites in 2026')
y=table(y+43,['District','Samples','Mean LST','High sites','High share'],[
['Kicukiro','208','35.12 °C','65','31.3%'],['Gasabo','613','34.66 °C','138','22.5%'],['Nyarugenge','175','33.45 °C','22','12.6%'],['All districts','996','34.55 °C','225','22.6%']],[.26,.17,.19,.18,.2],22.5,9.5,True)
y=p(y+11,'A high site reaches the 2016–2025 sample’s 90th percentile, approximately 36.84 °C. Shares describe sample points. They do not estimate how much land or how many residents experienced heat.',10)
y=box(y+15,'<b>Planning implication.</b> Start with the observed hotspots and verify conditions locally. The model’s mean absolute error was 1.62 °C, but it missed 178 of 225 hot observations in 2026. A low estimate alone should never rule out a site.',True)
end(y)
head(2,'Data and exploration','What the satellite sample shows')
y=p(105,'The supplied CSV contains <b>10,918 distinct locations</b> across 11 years. The project brief describes dry-season satellite data at 30 m resolution. The file contains points and years, without scene IDs, exact dates or quality masks. Those details could not be independently verified.')
y=image(y+12,results/'overview.png')
y=p(y+7,'The sample means for 2016 and 2026 were 34.55 °C when rounded to two decimals. The annual mean fell to 30.05 °C in 2017 and peaked at 34.81 °C in 2023. Sites differ each year, so these fluctuations alone cannot establish a sustained citywide warming trend.',10.2)
title(y+30,'Built-up sites tended to be hotter')
y=image(y+41,results/'associations.png')
y=p(y+6,'Dots represent individual samples. Dark lines connect means within 20 equal-count groups. Temperature rose with the built-up index (NDBI) and fell with the vegetation index (NDVI). The water index (NDWI) correlated strongly with NDVI (r = −0.96), limiting separate interpretation.',10.2)
y=box(y+13,'<b>Data audit.</b> All nine columns passed numeric, missing-value, duplicate and range checks. The earlier 20–39 °C filter discarded 212 hot readings and one cool reading. Keeping the full 19.65–43.44 °C range preserves these observations. The revised target remains in Celsius.')
end(y)
head(3,'Modelling','How the model was selected')
y=p(105,'PyCaret 3.3.2 trained 15 regressors, including a training-mean baseline. Each validation year from 2022 through 2025 used all earlier years for fitting. The 9,922 development rows excluded 2026. The ranking gives each validation year equal weight.',10.5)
y=p(y+9,'The initial model used eight inputs and five derived terms. These captured built-up minus vegetation, their product, vegetation squared, a location interaction and a terrain interaction. Each fold fitted its own standardization. District labels served only for reporting.',10.5)
board=list(csv.DictReader((results/'leaderboard.csv').open()))
rows=[[r['Model']]+[f"{float(r[k]):.4f}" for k in ['RMSE','MAE','R2','SD']] for r in board]
y=table(y+15,['Candidate','RMSE (°C)','MAE (°C)','Mean R²','SD (°C)'],rows,[.39,.16,.15,.15,.15],20.6,9.1,True)
y=p(y+7,'RMSE is root mean squared error. MAE is mean absolute error. SD measures the spread of annual RMSE. Lower errors are better. R² measures performance relative to the variation in the evaluation data.',9.1,color=grey)
title(y+27,'Removing year improved performance')
y=p(y+37,'Huber regression downweights large residuals. It led Bayesian ridge by less than 0.001 °C, too small a difference to establish clear superiority. The refinement compared 15 variants, including different loss settings, richer interactions and reduced input sets.',10.2)
y=box(y+13,'<b>Selected fit.</b> Removing calendar year lowered mean validation RMSE from 2.229 to 2.108 °C, a 5.4% reduction. The final model uses seven original inputs and five engineered features. Changing the year selects different observations in the app.')
end(y)
head(4,'Validation','The model misses many hot sites')
y=p(105,'The selected model was fitted through 2025 and tested on 996 observations from 2026. It reduced RMSE from 3.28 °C for the training mean to <b>2.03 °C</b>. Test R² was 0.473. Across these sites, 90% of absolute errors were at or below approximately 3.30 °C.')
y=image(y+15,results/'errors.png')
y=p(y+4,'The diagonal marks exact agreement. Negative errors indicate underestimation. Orange points mark observations at or above the historical high threshold.',9.2,color=grey)
rows=[[r['Group'],r['n']]+[f"{float(r[k]):.2f}" for k in ['MAE','RMSE','Bias']] for r in csv.DictReader((results/'diagnostics.csv').open())]
y=table(y+14,['2026 sample','Sites','MAE (°C)','RMSE (°C)','Bias (°C)'],rows,[.34,.12,.18,.18,.18],21.5,9.4)
y=box(y+15,'<b>Hotspot detection.</b> Of 69 sites flagged high, 47 were truly high (68.1% precision). Of 225 observed high sites, the model found only 47 (20.9% recall). At those 225 sites the model underestimated temperature by 2.21 °C on average.',True)
title(y+28,'Transfer to other locations')
y=p(y+39,'A separate test withheld each of five equal-count longitude bands in turn using development years. RMSE ranged from 2.22 to 2.54 °C. Adjacent bands had no buffer, so nearby training points may make this check optimistic. The model needs validation in new seasons and locations.',10.2)
end(y)
head(5,'Scenarios','What could more vegetation change?')
y=p(105,'The dashboard compares two sets of inputs at the same location. The example below uses the hottest observation in the file, sample 5008 in Gasabo in 2021. Its observed surface temperature was <b>43.44 °C</b>. The refitted model estimated only 35.71 °C, illustrating why a scenario needs a measured reference.')
title(y+33,'A hypothetical increase of 0.10 in NDVI')
y=table(y+45,['Input or estimate','Starting site','Greener site','Change'],[
['Vegetation index (NDVI)','0.385','0.485','+0.100'],
['Built-up index (NDBI)','0.080','0.010','−0.071'],
['Water index (NDWI)','−0.485','−0.545','−0.060'],
['Predicted surface temperature','35.71 °C','34.28 °C','−1.43 °C']],[.45,.19,.19,.17],25,9.5)
y=p(y+8,'Changes use unrounded values. The site is at latitude −1.86677 and longitude 30.18100, with elevation 1,668 m and slope 19.61°. The final model includes this site in its training data.',9.2,color=grey)
y=p(y+14,'The app selects 300 similar samples within the district using coordinates, elevation and NDVI. It estimates how NDBI and NDWI vary with NDVI in that group, then shifts both indices along those local relationships. Terrain and location remain fixed. The app limits adjusted indices to their observed ranges.',10.3)
y=box(y+13,'<b>Interpretation.</b> The model estimates a 1.43 °C difference between the two scenarios. This difference is smaller than the 1.62 °C average absolute test error for individual temperatures. The project has no paired intervention measurements to validate the cooling effect itself.',True)
title(y+31,'Which inputs did the model rely on?')
y=p(y+41,'Shuffling each original input across the 2026 test sites and rebuilding the features increased RMSE most for NDVI (+1.51 °C), NDWI (+1.48 °C) and NDBI (+0.96 °C). Longitude added 0.12 °C. Latitude, elevation and slope each changed RMSE by less than 0.01 °C.',10.4)
y=p(y+12,'These averages come from 12 shuffles per input. Shuffling correlated indices can create unlikely combinations. The results describe model reliance and cannot identify the independent impact of trees, water or buildings.',10.4)
title(y+31,'A field check before investment')
y=p(y+42,'Visit candidate sites at comparable times, document shade and surface materials, and compare planned sites with similar untreated areas before and after greening. Collect air temperature separately if the goal is to assess resident exposure.',10.3)
end(y)
head(6,'Delivery','Using the Kigali Heat Atlas')
y=p(104,'Open Forecast for future years (pages 7–8). For individual sites, open Prediction, choose a sample or enter coordinates, then adjust vegetation and save a comparison. Heat map shows observed sites. Model results covers the 2026 site test.',10.5)
y=image(y+12,docs/'dashboard.png',W-44,L+22)
title(y+25,'Running and reviewing the project')
y=p(y+35,'Extract the ZIP into one folder. On Windows with Python 3.11 and the Python launcher installed, open <b>Run_Kigali.bat</b>. The first run downloads dependencies. The README includes manual commands, optional FastAPI use and container instructions.',10.1)
y=p(y+9,'The executed notebook documents the full analysis. SQLite loads the clean samples at startup and stores saved comparisons for the current session. Export comparisons before refreshing. The two final model formats use all 10,918 rows. The separate validation export preserves the 2026 test.',10.1)
title(y+25,'Sources and scope')
y=p(y+34,'Project inputs supplied in December 2026 include Kigali_UHI_ML_2016_2026.csv, the Kigali UHI problem statement and the original training notebook. The point data support surface temperature analysis. Without a rural reference they cannot measure urban heat island intensity.',9.4)
y=p(y+8,'District outlines: Open Data Rwanda, 2012, via <link href="https://www.geoboundaries.org/api/current/gbOpen/RWA/ADM2/" color="#08766D">geoBoundaries gbOpen RWA ADM2</link> (RWA-ADM2-39286606), <link href="https://creativecommons.org/licenses/by/4.0/" color="#08766D">CC BY 4.0</link>. The project extracts the three Kigali districts and simplifies only the dashboard outlines. Model comparison uses the <link href="https://pycaret.readthedocs.io/en/latest/api/regression.html" color="#08766D">PyCaret regression API</link>.',9.1,color=grey)
end(y)
head(7,'Forecasts','What could future dry seasons look like?')
with (results/'forecasts.csv').open(encoding='utf-8') as file:
    rows=list(csv.DictReader(file))
assert len(rows)==40 and rows[0]['Origin']=='2026' and rows[0]['Method']=='Recent + damped'
values={(r['Area'],int(r['Year'])):float(r['Forecast_C']) for r in rows}
assert abs(values['Kigali',2027]-33.75336)<.0001
y=p(105,'The forecast for Kigali’s sampled surfaces averages <b>33.8 °C in 2027</b>, compared with 34.5 °C observed in 2026. The approximate model range spans <b>31.5 to 36.0 °C</b>. The difference from 2026 is too small to conclude that the city is cooling.',10.6)
y=image(y+16,results/'forecast.png')
title(y+25,'Forecast mean surface temperatures (°C)')
body=[[str(year)]+[f'{values[area,year]:.2f}' for area in ['Kigali','Gasabo','Kicukiro','Nyarugenge']]+['1–5 years' if year<=2031 else 'Extended'] for year in range(2027,2037)]
y=table(y+37,['Year','Kigali','Gasabo','Kicukiro','Nyarugenge','Horizon'],body,[.115,.13,.148,.16,.21,.237],18,9.1)
y=p(y+11,'The city average gives each sample equal weight within a year. Locations and sample counts change each season. The district averages describe future samples under similar conditions. They cannot locate future street-level hotspots.',10)
y=box(y+13,'<b>Planning use.</b> Only the first five forecast horizons have historical comparisons. The 2032–2036 outlook illustrates what the same model would produce if its assumptions continued. It cannot establish a long-term climate trend.',True)
end(y)
head(8,'Forecast checks','How much trust should we place in a forecast?')
y=p(107,'The dataset has 10,918 locations but just <b>11 annual observations per area</b>. Each forecast uses earlier annual means. We first trained on 2016–2020 and checked forecasts against later years, then moved the training cutoff forward one year at a time.',10.5)
title(y+31,'Comparing six approaches')
with (results/'forecast_comparison.csv').open(encoding='utf-8') as file:
    comp=list(csv.DictReader(file))
y=table(y+44,['Method','Kigali error (°C)','Combined error (°C)'],[[r['Method'],f"{float(r['Kigali']):.3f}",f"{float(r['Balanced_MAE_C']):.3f}"] for r in comp],[.41,.27,.32],19,9.5,True)
y=p(y+11,'Each forecast horizon receives equal weight. Half the combined score comes from Kigali and the other half from the three districts together. The selected method averages the last three years with a trend that gradually levels off. Its lead over the three-year average is only about 0.01 °C.',10.2)
title(y+27,'Kigali’s historical forecast errors')
with (results/'forecast_errors.csv').open(encoding='utf-8') as file:
    checked=[r for r in csv.DictReader(file) if r['Area']=='Kigali']
y=table(y+38,['Years ahead','Checks','Average miss (°C)','Signed error (°C)'],[[r['Lead'],r['Trials'],f"{float(r['MAE_C']):.2f}",f"{float(r['Bias_C']):+.2f}"] for r in checked],[.22,.17,.31,.30],19.2,9.5)
y=p(y+12,'A negative signed error means estimates were too low on average. The same checks informed model choice. Some checks share target years and only two forecasts reached five years ahead. The errors can change substantially when a new season arrives.',10.1)
y=box(y+13,'<b>Reading the range.</b> The 80% range assumes that annual variation around the trend remains similar and independent. Its coverage is uncertain. New land use, weather extremes and shifts in sampling can move the actual result outside the range.')
y=p(y+12,'Source files include forecast_history.csv, forecast_trials.csv and forecast_errors.csv. Use train_forecast.py to refresh the outlook when another complete dry season becomes available.',9.4,color=grey)
end(y)
c.save()
