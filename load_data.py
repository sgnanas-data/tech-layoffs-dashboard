"""Run this once to (re)load the CSV into SQLite."""
import csv, sqlite3
from pathlib import Path

DB = Path(__file__).parent / "layoffs.db"
CSV = Path(__file__).parent / "data" / "Cleaned_tech_layoffs.csv"

conn = sqlite3.connect(DB)
cur = conn.cursor()
cur.execute("DROP TABLE IF EXISTS layoffs")
cur.execute('''
CREATE TABLE layoffs (
    id INTEGER PRIMARY KEY,
    company TEXT, location_hq TEXT, region TEXT, us_state TEXT,
    country TEXT, continent TEXT, laid_off REAL, date_layoffs TEXT,
    percentage REAL, company_size_before REAL, company_size_after REAL,
    industry TEXT, stage TEXT, money_raised_mil REAL,
    year INTEGER, latitude REAL, longitude REAL
)''')

with open(CSV) as f:
    for r in csv.DictReader(f):
        def s(v): return float(v) if v.strip() else None
        cur.execute('''
        INSERT INTO layoffs (company,location_hq,region,us_state,country,continent,
        laid_off,date_layoffs,percentage,company_size_before,company_size_after,
        industry,stage,money_raised_mil,year,latitude,longitude)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
            r['Company'], r['Location_HQ'], r['Region'], r['USState'],
            r['Country'], r['Continent'], s(r['Laid_Off']), r['Date_layoffs'],
            s(r['Percentage']), s(r['Company_Size_before_Layoffs']),
            s(r['Company_Size_after_layoffs']), r['Industry'], r['Stage'],
            s(r['Money_Raised_in__mil']),
            int(r['Year']) if r['Year'].strip() else None,
            s(r['latitude']), s(r['longitude'])
        ))

conn.commit()
print(f"Loaded {cur.execute('SELECT COUNT(*) FROM layoffs').fetchone()[0]} rows.")
conn.close()
