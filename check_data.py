import sqlite3
conn = sqlite3.connect('database/analytics.db')
tables = ['customers', 'products', 'orders', 'order_items', 'employees']
for t in tables:
    count = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f'{t}: {count} rows')
conn.close()
