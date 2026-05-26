import sqlite3
conn = sqlite3.connect('layoffs.db')
cur = conn.cursor()

print('=== YEAR BREAKDOWN ===')
for r in cur.execute('SELECT year, COUNT(*) as events, SUM(laid_off) as total FROM layoffs GROUP BY year ORDER BY year').fetchall():
    print(f'  {r[0]}: {r[1]} events, {int(r[2]):,} jobs')

print()
print('=== DUPLICATE CHECK ===')
dups = cur.execute('SELECT company, date_layoffs, laid_off, COUNT(*) as cnt FROM layoffs GROUP BY company, date_layoffs, laid_off HAVING cnt > 1 LIMIT 5').fetchall()
print('DUPLICATES FOUND:' if dups else 'No duplicates.')
for d in dups: print(' ', d)

print()
print('=== 2026 TOP 5 ===')
for r in cur.execute('SELECT company, SUM(laid_off), country FROM layoffs WHERE year=2026 GROUP BY company ORDER BY SUM(laid_off) DESC LIMIT 5').fetchall():
    print(f'  {r[0]}: {int(r[1]):,} ({r[2]})')

conn.close()