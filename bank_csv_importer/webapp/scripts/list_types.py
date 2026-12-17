import sqlite3
conn = sqlite3.connect('..\\transactions.db')
cur = conn.cursor()
cur.execute('SELECT type, COUNT(*) FROM transactions GROUP BY type ORDER BY COUNT(*) DESC')
rows = cur.fetchall()
for t, c in rows:
    print(repr(t), c)
conn.close()
