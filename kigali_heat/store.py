"""The SQLite catalogue is rebuilt if the clean file changes. Saves are private to a session."""
import hashlib
import json
import os
import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path
import pandas as pd
from .data import RESULTS,RAW
from .service import predict,summary

def db_path():
    return Path(os.getenv('KIGALI_DB',str(Path(tempfile.gettempdir())/'kigali_heat_v1'/'heat.sqlite3')))

@contextmanager
def connect():
    p=db_path()
    p.parent.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(p,timeout=30)
    try:
        with db:
            yield db
    finally:
        db.close()

def initialize():
    src=RESULTS/'clean.csv'
    key=hashlib.sha256(src.read_bytes()).hexdigest()
    with connect() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS metadata (digest TEXT PRIMARY KEY)')
        db.execute('''CREATE TABLE IF NOT EXISTS scenarios
         (id INTEGER PRIMARY KEY, owner TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
          district TEXT, model_id TEXT, baseline REAL, scenario REAL, inputs TEXT, changes TEXT)''')
        db.execute("DELETE FROM scenarios WHERE created < datetime('now','-1 day')")
        if db.execute('SELECT digest FROM metadata').fetchone()!=(key,):
            d=pd.read_csv(src)
            db.execute('DROP TABLE IF EXISTS samples')
            db.execute('''CREATE TABLE samples (Year INTEGER,Latitude REAL, Longitude REAL,
                NDVI REAL,NDBI REAL,NDWI REAL,Elevation REAL,Slope REAL,LST REAL,District TEXT)''')
            db.executemany('INSERT INTO samples VALUES(?,?,?,?,?,?,?,?,?,?)',
                           d[RAW+['LST','District']].itertuples(index=False,name=None))
            db.execute('CREATE INDEX region_year ON samples(District,Year)')
            db.execute('DELETE FROM metadata')
            db.execute('INSERT INTO metadata VALUES(?)',(key,))
    return key

def observations():
    with connect() as db:
        return pd.read_sql_query('SELECT * FROM samples',db)

def save(owner,row,changed):
    before,after=predict(row),predict(changed)
    encode=lambda r:json.dumps({k:float(r[k]) for k in RAW})
    with connect() as db:
        db.execute('''INSERT INTO scenarios(owner,district,model_id,baseline,scenario,inputs,changes)
                      VALUES(?,?,?,?,?,?,?)''',(owner,before['district'],summary()['model_sha256'],
                       before['predicted_LST'],after['predicted_LST'],encode(row),encode(changed)))

def history(owner):
    with connect() as db:
        return pd.read_sql_query('''SELECT created AS UTC,district AS District,baseline AS Base,
        scenario AS Scenario,scenario-baseline AS Change,inputs,changes,model_id
        FROM scenarios WHERE owner=? ORDER BY id DESC''',db,params=(owner,))

def clear(owner):
    with connect() as db:
        db.execute('DELETE FROM scenarios WHERE owner=?',(owner,))
