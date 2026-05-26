# Tech Layoffs Dashboard 2020 to 2026

Built this on a Sunday night because everyone in my feed keeps asking where to move for tech jobs. Figured the data should answer that.

## What it shows

656K jobs lost across 1,908 layoff events from 2020 to 2026. The dashboard has a year-by-year trend line (2023 was brutal), top 10 hardest-hit companies, a treemap of industries, and a layoff rate chart comparing the US, UK, India, Germany, Ireland, Singapore and Australia normalized by workforce size so the numbers are actually comparable.

## Stack
Python, FastAPI, SQLite, Chart.js

## How to run

pip install -r requirements.txt
python load_data.py
python main.py

Then open http://localhost:8000

## Data
Kaggle 2020 to 2025, plus scraped 2026 data from public layoff trackers.

## What I would add next
Real-time scraping so the 2026 numbers update automatically.
