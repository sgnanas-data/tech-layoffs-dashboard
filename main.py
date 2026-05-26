import sqlite3
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

app = FastAPI()

DB = Path(__file__).parent / "layoffs.db"


@app.on_event("startup")
def fix_data():
    conn = sqlite3.connect(DB)
    conn.execute("UPDATE layoffs SET company = 'Salesforce' WHERE company = 'SaleSan Francisco Bay Areaorce'")
    conn.commit()
    conn.close()

def query(sql, params=()):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


@app.get("/api/stats")
def stats():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    total = cur.execute("SELECT SUM(laid_off) FROM layoffs").fetchone()[0] or 0
    total_companies = cur.execute("SELECT COUNT(DISTINCT company) FROM layoffs").fetchone()[0]
    total_events = cur.execute("SELECT COUNT(*) FROM layoffs").fetchone()[0]
    avg_pct = cur.execute("SELECT AVG(percentage) FROM layoffs WHERE percentage IS NOT NULL").fetchone()[0] or 0

    conn.close()
    return {
        "total_laid_off": int(total),
        "total_companies": total_companies,
        "total_events": total_events,
        "avg_percentage": round(avg_pct, 1),
    }


@app.get("/api/by-year")
def by_year():
    rows = query("""
        SELECT year, SUM(laid_off) as total
        FROM layoffs
        WHERE year IS NOT NULL AND laid_off IS NOT NULL
        GROUP BY year
        ORDER BY year
    """)
    return rows


@app.get("/api/top-companies")
def top_companies():
    rows = query("""
        SELECT company, SUM(laid_off) as total
        FROM layoffs
        WHERE laid_off IS NOT NULL
        GROUP BY company
        ORDER BY total DESC
        LIMIT 10
    """)
    return rows


@app.get("/api/by-industry")
def by_industry():
    rows = query("""
        SELECT industry, SUM(laid_off) as total
        FROM layoffs
        WHERE industry IS NOT NULL AND industry != '' AND laid_off IS NOT NULL
        GROUP BY industry
        ORDER BY total DESC
        LIMIT 10
    """)
    return rows


@app.get("/api/by-country")
def by_country():
    rows = query("""
        SELECT country, SUM(laid_off) as total
        FROM layoffs
        WHERE country IS NOT NULL AND country != '' AND laid_off IS NOT NULL
        GROUP BY country
        ORDER BY total DESC
        LIMIT 12
    """)
    return rows


@app.get("/api/by-country-rate")
def by_country_rate():
    countries = ('USA', 'United Kingdom', 'India', 'Germany',
                 'Canada', 'Ireland', 'Australia', 'Singapore')
    placeholders = ','.join('?' for _ in countries)
    rows = query(f"""
        SELECT country,
               SUM(laid_off) * 100.0 / SUM(company_size_before) AS rate
        FROM layoffs
        WHERE country IN ({placeholders})
          AND laid_off IS NOT NULL
          AND company_size_before IS NOT NULL
          AND company_size_before > 0
        GROUP BY country
        ORDER BY rate DESC
    """, countries)
    for r in rows:
        r['rate'] = round(r['rate'], 1)
    return rows


@app.get("/", response_class=HTMLResponse)
def dashboard():
    html_path = Path(__file__).parent / "templates" / "index.html"
    return HTMLResponse(content=html_path.read_text())


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
