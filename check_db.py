import sqlite3
conn = sqlite3.connect('database/analytics.db')
cursor = conn.execute('SELECT department, COUNT(*) as count FROM employees GROUP BY department')
print('Departments:', cursor.fetchall())
conn.close()
