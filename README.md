# Tech Layoffs Dashboard (2020–2025)

**Portfolio Project II** — SQL analytics + single-page dark dashboard.

## Stack
Python · FastAPI · SQLite · Chart.js

## Setup
```bash
pip install -r requirements.txt
python load_data.py      # load CSV → SQLite (run once)
python main.py           # start server at http://localhost:8000
```

## Data
Source: [Kaggle — ulrikeherold/tech-layoffs-2020-2024](https://www.kaggle.com/datasets/ulrikeherold/tech-layoffs-2020-2024)
Place `Cleaned_tech_layoffs.csv` in the `data/` folder before running `load_data.py`.
