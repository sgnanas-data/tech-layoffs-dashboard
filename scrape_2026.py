"""
scrape_2026.py
--------------
Downloads 2026 tech-layoff data from a publicly maintained Google Sheet
(which aggregates sources including TrueUp.io, Bloomberg, Reuters, etc.)
and inserts new rows into layoffs.db.

Direct scraping of trueup.io is not feasible -- the site is behind
Cloudflare bot protection and returns 403 to all programmatic requests.
This sheet covers the same data and is updated through May 2026.

Source: https://docs.google.com/spreadsheets/d/1S8LHKLzoP8iRDg1zW8WTV0J-XlEUd5FLtgVyuxG9Fhk
"""

import sqlite3
import sys
from pathlib import Path

import pandas as pd

# -- Config ---------------------------------------------------
SHEET_CSV = (
    "https://docs.google.com/spreadsheets/d/"
    "1S8LHKLzoP8iRDg1zW8WTV0J-XlEUd5FLtgVyuxG9Fhk/export?format=csv"
)
DB = Path(__file__).parent / "layoffs.db"

# Map well-known HQ locations to countries
COUNTRY_MAP = {
    "san francisco": "USA", "new york": "USA", "seattle": "USA",
    "austin": "USA", "los angeles": "USA", "boston": "USA",
    "chicago": "USA", "denver": "USA", "atlanta": "USA",
    "miami": "USA", "dallas": "USA", "washington": "USA",
    "pittsburgh": "USA", "portland": "USA", "detroit": "USA",
    "minneapolis": "USA", "philadelphia": "USA", "houston": "USA",
    "phoenix": "USA", "raleigh": "USA", "nashville": "USA",
    "salt lake city": "USA", "san diego": "USA", "san jose": "USA",
    "santa monica": "USA", "palo alto": "USA", "mountain view": "USA",
    "sunnyvale": "USA", "redmond": "USA", "menlo park": "USA",
    "cupertino": "USA", "irvine": "USA", "plano": "USA",
    "london": "United Kingdom", "dublin": "Ireland",
    "berlin": "Germany", "munich": "Germany", "hamburg": "Germany",
    "paris": "France", "amsterdam": "Netherlands",
    "stockholm": "Sweden", "helsinki": "Finland", "oslo": "Norway",
    "toronto": "Canada", "vancouver": "Canada", "montreal": "Canada",
    "sydney": "Australia", "melbourne": "Australia",
    "singapore": "Singapore", "tokyo": "Japan",
    "bangalore": "India", "bengaluru": "India", "mumbai": "India",
    "hyderabad": "India", "delhi": "India", "gurgaon": "India",
    "pune": "India", "chennai": "India", "noida": "India",
    "tel aviv": "Israel", "jerusalem": "Israel",
    "beijing": "China", "shanghai": "China", "shenzhen": "China",
    "lagos": "Nigeria", "nigeria": "Nigeria", "nairobi": "Kenya",
    "são paulo": "Brazil", "sao paulo": "Brazil",
    "buenos aires": "Argentina", "mexico city": "Mexico",
}

# US state detection -- if HQ contains ", XX" at end, extract state
US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
    "DC",
}

CONTINENT_MAP = {
    "USA": "North America", "Canada": "North America", "Mexico": "North America",
    "United Kingdom": "Europe", "Ireland": "Europe", "Germany": "Europe",
    "France": "Europe", "Netherlands": "Europe", "Sweden": "Europe",
    "Finland": "Europe", "Norway": "Europe", "Spain": "Europe",
    "Italy": "Europe", "Switzerland": "Europe", "Belgium": "Europe",
    "Austria": "Europe", "Denmark": "Europe", "Poland": "Europe",
    "India": "Asia", "Singapore": "Asia", "Japan": "Asia",
    "China": "Asia", "South Korea": "Asia", "Israel": "Asia",
    "Australia": "Oceania", "New Zealand": "Oceania",
    "Brazil": "South America", "Argentina": "South America",
    "Nigeria": "Africa", "Kenya": "Africa", "South Africa": "Africa",
}


def parse_hq(hq_raw: str) -> tuple[str, str, str]:
    """Return (location_hq, us_state, country) from raw HQ string."""
    if not isinstance(hq_raw, str) or not hq_raw.strip():
        return ("", "", "")

    hq = hq_raw.strip()
    us_state = ""
    country = ""

    # Check for ", STATE" pattern  (e.g. "Cheyenne, WY")
    parts = [p.strip() for p in hq.split(",")]
    if len(parts) >= 2 and parts[-1].upper() in US_STATES:
        us_state = parts[-1].upper()
        country = "USA"
        location = parts[0]
    else:
        location = hq
        # Try to match city to country
        for city_key, c in COUNTRY_MAP.items():
            if city_key in hq.lower():
                country = c
                break

    return (location, us_state, country)


def main():
    print("=" * 60)
    print("  scrape_2026.py -- 2026 Layoff Data Importer")
    print("=" * 60)

    # -- 1. Download ------------------------------------------
    print("\n[1/4] Downloading Google Sheet CSV …")
    try:
        df = pd.read_csv(SHEET_CSV)
    except Exception as e:
        print(f"  FAIL -- Download failed: {e}")
        sys.exit(1)
    print(f"  OK -- Downloaded {len(df):,} total rows")

    # -- 2. Filter to 2026 -----------------------------------
    print("\n[2/4] Filtering to 2026 entries …")
    df.columns = [c.strip() for c in df.columns]
    date_col = [c for c in df.columns if "date" in c.lower()][0]
    df["date_parsed"] = pd.to_datetime(df[date_col], format="mixed", errors="coerce")
    df_2026 = df[df["date_parsed"].dt.year == 2026].copy()
    print(f"  OK -- Found {len(df_2026)} rows for 2026")

    if df_2026.empty:
        print("  Nothing to import.")
        return

    # -- 3. Transform to DB schema ---------------------------
    print("\n[3/4] Transforming data …")
    company_col = [c for c in df_2026.columns if "company" in c.lower()][0]
    layoff_col = [c for c in df_2026.columns if "reported layoffs" in c.lower()][0]
    pct_col = [c for c in df_2026.columns if "% of company" in c.lower()][0]
    industry_col = "Industry"
    hq_col = "HQ"

    rows = []
    for _, r in df_2026.iterrows():
        # Parse layoff count
        try:
            laid_off = int(float(str(r[layoff_col]).replace(",", "")))
        except (ValueError, TypeError):
            laid_off = None

        # Parse percentage
        pct_raw = str(r[pct_col]).replace("%", "").strip()
        try:
            percentage = float(pct_raw)
        except (ValueError, TypeError):
            percentage = None

        # Calculate company size before layoff
        company_size_before = None
        company_size_after = None
        if laid_off and percentage and percentage > 0:
            company_size_before = round(laid_off / (percentage / 100))
            company_size_after = company_size_before - laid_off

        # Parse HQ
        location_hq, us_state, country = parse_hq(
            r.get(hq_col, "") if hq_col in df_2026.columns else ""
        )
        continent = CONTINENT_MAP.get(country, "")

        # Date
        date_str = r["date_parsed"].strftime("%Y-%m-%d") if pd.notna(r["date_parsed"]) else None

        # Industry
        industry = str(r.get(industry_col, "")).strip()
        if industry in ("nan", ""):
            industry = None

        rows.append((
            str(r[company_col]).strip(),  # company
            location_hq,                  # location_hq
            "",                           # region
            us_state,                     # us_state
            country,                      # country
            continent,                    # continent
            laid_off,                     # laid_off
            date_str,                     # date_layoffs
            percentage,                   # percentage
            company_size_before,          # company_size_before
            company_size_after,           # company_size_after
            industry,                     # industry
            None,                         # stage
            None,                         # money_raised_mil
            2026,                         # year
            None,                         # latitude
            None,                         # longitude
        ))

    print(f"  OK -- Prepared {len(rows)} rows")

    # -- 4. Insert into DB -----------------------------------
    print(f"\n[4/4] Inserting into {DB.name} …")
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    # Check for existing 2026 data
    existing = cur.execute("SELECT COUNT(*) FROM layoffs WHERE year = 2026").fetchone()[0]
    if existing:
        print(f"  WARN - Found {existing} existing 2026 rows -- deleting before re-import")
        cur.execute("DELETE FROM layoffs WHERE year = 2026")

    cur.executemany("""
        INSERT INTO layoffs (
            company, location_hq, region, us_state, country, continent,
            laid_off, date_layoffs, percentage,
            company_size_before, company_size_after,
            industry, stage, money_raised_mil, year, latitude, longitude
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, rows)
    conn.commit()

    # Verify
    count = cur.execute("SELECT COUNT(*) FROM layoffs WHERE year = 2026").fetchone()[0]
    total_jobs = cur.execute("SELECT SUM(laid_off) FROM layoffs WHERE year = 2026").fetchone()[0] or 0
    top = cur.execute("""
        SELECT company, laid_off FROM layoffs
        WHERE year = 2026 AND laid_off IS NOT NULL
        ORDER BY laid_off DESC LIMIT 10
    """).fetchall()

    conn.close()

    # -- Summary ---------------------------------------------
    print(f"  OK -- Inserted {count} rows for 2026")
    print(f"\n{'=' * 60}")
    print(f"  SUMMARY")
    print(f"{'=' * 60}")
    print(f"  Rows added:       {count}")
    print(f"  Total jobs lost:  {int(total_jobs):,}")
    print(f"\n  Top 10 largest layoffs in 2026:")
    print(f"  {'Company':<28} {'Laid Off':>10}")
    print(f"  {'-' * 28} {'-' * 10}")
    for company, n in top:
        print(f"  {company:<28} {int(n):>10,}")
    print(f"\n{'=' * 60}")
    print("  Done. Dashboard will show 2026 data on next reload.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
